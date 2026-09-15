"""Run one scientist/wait/verifier state machine, then return control to the caller."""

import argparse
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import time

import yaml

import task_io


ROOT = Path(__file__).resolve().parent


def disabled_skill_arguments(root, roots=None):
    """Disable discovered Skills for this Codex process without changing user config."""
    if roots is None:
        home = Path.home()
        codex_home = Path(os.environ.get("CODEX_HOME", str(home / ".codex")))
        roots = [home / ".agents/skills", codex_home / "skills",
                 codex_home / "plugins", Path("/etc/codex/skills")]
        roots.extend(parent / ".agents/skills" for parent in [Path(root), *Path(root).parents])
    paths, visited = set(), set()
    for skill_root in roots:
        for directory, children, files in os.walk(skill_root, followlinks=True):
            parent = Path(directory).resolve()
            if parent in visited:
                children.clear()
                continue
            visited.add(parent)
            children[:] = [name for name in children if name not in {".git", "node_modules", "__pycache__"}]
            if "SKILL.md" in files:
                paths.add(str(parent / "SKILL.md"))
    entries = ",".join("{path=" + json.dumps(path) + ",enabled=false}" for path in sorted(paths))
    return ["-c", "skills.config=[" + entries + "]", "--disable", "skill_search"]


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(path)


def role_schema(role, kind="training"):
    nullable_text = {"type": ["string", "null"]}
    if kind not in task_io.TASK_KINDS:
        raise ValueError("Unknown task kind")
    if role == "scientist" and kind == "analysis":
        properties = {
            "status": {"type": "string", "enum": ["completed", "blocked"]},
            "report_path": nullable_text,
            "evidence": {"type": "array", "items": {"type": "string"}},
            "reason": nullable_text,
        }
    elif role == "scientist":
        properties = {key: nullable_text for key in (
            "worktree", "branch", "code_commit", "run_dir", "purpose_path",
            "status_path", "result_path", "command", "startup_evidence", "reason",
        )}
        properties.update({
            "status": {"type": "string", "enum": ["running", "blocked"]},
            "pid": {"type": ["integer", "null"]},
            "process_start_ticks": {"type": ["integer", "null"]},
        })
    else:
        properties = {
            "compliance": {"type": "string", "enum": ["pass", "fail", "uncertain"]},
            "execution": {"type": "string", "enum": ["completed", "failed", "incomplete"]},
            "summary": {"type": "string"},
            "evidence": {"type": "array", "items": {"type": "string"}},
            "memory_entry": nullable_text,
            "recommendation": {"type": "string", "enum": ["continue", "stop"]},
        }
    properties["experiment_id"] = {"type": "string"}
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def validate_handoff(task, experiment_id, report):
    if report.get("experiment_id") != experiment_id:
        raise ValueError("Scientist experiment identity mismatch")
    if report.get("status") == "blocked":
        if not report.get("reason"):
            raise ValueError("Blocked scientist must explain the reason")
        return
    if report.get("status") != "running":
        raise ValueError("Invalid scientist status")
    worktree = f"{task['worktree_root']}/{experiment_id}"
    run = f"{task['run_root']}/{experiment_id}"
    expected = {
        "worktree": worktree, "branch": f"autoresearch/{experiment_id}",
        "run_dir": run, "purpose_path": f"{worktree}/EXPERIMENT.md",
        "status_path": f"{run}/execution.json", "result_path": f"{run}/result.json",
    }
    if any(report.get(key) != value for key, value in expected.items()):
        raise ValueError("Handoff paths/branch must belong to this experiment")
    for key in ("pid", "process_start_ticks"):
        if type(report.get(key)) is not int or report[key] <= 0:
            raise ValueError(f"Invalid process identity: {key}")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", report.get("code_commit") or ""):
        raise ValueError("A complete experiment commit is required")
    if not report.get("command") or not report.get("startup_evidence"):
        raise ValueError("Actual command and job-submission evidence are required")


def validate_analysis_handoff(root, experiment_id, report):
    if report.get("experiment_id") != experiment_id:
        raise ValueError("Analysis experiment identity mismatch")
    if report.get("status") == "blocked":
        if not report.get("reason"):
            raise ValueError("Blocked analysis must explain the reason")
        return
    if report.get("status") != "completed":
        raise ValueError("Invalid analysis status")
    path = task_io.experiment_dir(root, experiment_id) / "analysis.md"
    if report.get("report_path") != str(path) or not path.is_file() or not path.read_text().strip():
        raise ValueError("Analysis requires a non-empty report in its experiment directory")
    evidence = report.get("evidence")
    if not isinstance(evidence, list) or not evidence or any(not isinstance(v, str) or not v.strip() for v in evidence):
        raise ValueError("Completed analysis requires evidence references")


def commit_memory(root, report):
    entry = report.get("memory_entry")
    approved = report.get("compliance") == "pass" and report.get("execution") == "completed"
    if not approved:
        if entry:
            raise ValueError("Unverified results cannot enter shared memory")
        return
    if not isinstance(entry, str) or not entry.strip():
        raise ValueError("Verified experiment requires a memory entry")
    path = Path(root) / "memory.md"
    current = path.read_text()
    marker = f"<!-- experiment:{report['experiment_id']} -->"
    if marker not in current:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(current.rstrip() + f"\n\n{marker}\n## {report['experiment_id']}\n\n{entry.strip()}\n")
        temporary.replace(path)


def ssh_json(task, program, payload):
    command = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
               task["ssh_host"], "python3", "-c", shlex.quote(program),
               shlex.quote(json.dumps(payload))]
    result = subprocess.run(command, capture_output=True, text=True,
                            timeout=task["ssh_timeout_seconds"])
    if result.returncode:
        raise ConnectionError(result.stderr.strip() or "SSH failed")
    return json.loads(result.stdout)


PROBE = '''
import json, sys
from pathlib import Path
p = json.loads(sys.argv[1])
status_path = Path(p['status_path'])
status = json.loads(status_path.read_text()) if status_path.is_file() else {}
if status and any(status.get(k) != p[k] for k in ['experiment_id', 'pid', 'process_start_ticks']):
    print(json.dumps({'phase': 'lost', 'reason': 'Execution record identity mismatch'}))
    sys.exit(0)
proc = Path('/proc') / str(p['pid'])
try:
    fields = (proc / 'stat').read_text().rsplit(')', 1)[1].split()
    alive = int(fields[19]) == p['process_start_ticks'] and fields[0] != 'Z'
except FileNotFoundError:
    alive = False
exit_code = status.get('exit_code')
if alive:
    output = {'phase': 'running'}
elif type(exit_code) is int:
    output = {'phase': 'finished', 'exit_code': exit_code}
else:
    output = {'phase': 'lost', 'reason': 'Process absent and no final exit code'}
print(json.dumps(output))
'''


def check_setup(root, task, kind="training"):
    if not shutil.which("codex"):
        raise RuntimeError("codex is not installed")
    for name in ("AGENTS.md", "roles/AGENTS.md", "memory.md", "prompts/scientist.md", "prompts/verifier.md"):
        if not (root / name).is_file():
            raise RuntimeError(f"Missing {name}")
    if task.get("search_eval_test") is not False:
        raise ValueError("Research searches must disable Test")
    if kind == "analysis":
        return {"status": "ready", "kind": "analysis"}
    program = '''
import json, subprocess, sys
from pathlib import Path
t=json.loads(sys.argv[1])
for name in ['python','normalization_stats_path']:
    assert Path(t[name]).is_file(), name
assert (Path(t['data_location'])/'metadata.csv').is_file()
subprocess.run(['git','-C',t['project'],'cat-file','-e',t['base_commit']+'^{commit}'],check=True)
baseline_metric=None
if t.get('baseline_result'):
    r=json.loads(Path(t['baseline_result']).read_text())
    assert r['status']=='completed' and Path(r['best_checkpoint']).is_file()
    baseline_metric=r['required_metrics'][t['primary_metric']]
print(json.dumps({'status':'ready','base_commit':t['base_commit'],
                 'baseline_metric':baseline_metric}))
'''
    return ssh_json(task, program, task)


def call_codex(root, task, role, experiment_id, context):
    if role not in {"scientist", "verifier"}:
        raise ValueError("Unknown execution role")
    directory = root / "experiments" / experiment_id
    directory.mkdir(parents=True, exist_ok=True)
    protected = [root / name for name in (
        "AGENTS.md", "task.yaml", "README.md", "changelog.md", "memory.md", "loop.py", "state.json",
        "prompts/scientist.md", "prompts/verifier.md",
        "roles/AGENTS.md", "goal.md", "task_io.py",
    )]
    protected.extend([directory / "input.json", directory / "task.md"])
    if role == "verifier" and context.get("task_kind") == "analysis":
        protected.append(directory / "analysis.md")
    before = {path: path.read_bytes() if path.exists() else None for path in protected}
    prompt = (root / "prompts" / f"{role}.md").read_text()
    prompt += "\n\nInvocation context:\n" + json.dumps(context, ensure_ascii=False, indent=2)
    try:
        with tempfile.TemporaryDirectory(prefix="autoresearch-schema-") as temporary:
            schema = Path(temporary) / "schema.json"
            output = Path(temporary) / "response.json"
            write_json(schema, role_schema(role, kind=context.get("task_kind", "training")))
            command = ["codex", "exec", "--skip-git-repo-check",
                       "--approve-for-me", "--cd", str(root / "roles"), "--add-dir", str(root), "--json",
                       "--output-schema", str(schema), "--output-last-message", str(output)]
            if task.get("disable_skills", True):
                command.extend(disabled_skill_arguments(root))
            if task.get("codex_model"):
                command.extend(["--model", task["codex_model"]])
            command.append("-")
            with (directory / f"{role}.log").open("a") as log:
                result = subprocess.run(command, input=prompt, text=True, cwd=root,
                                        stdout=log, stderr=subprocess.STDOUT,
                                        timeout=task["agent_timeout_seconds"])
            if result.returncode:
                raise RuntimeError(f"{role} exited {result.returncode}; inspect {directory}")
            report = json.loads(output.read_text())
    finally:
        for path, content in before.items():
            if (path.read_bytes() if path.exists() else None) != content:
                raise RuntimeError(f"Role modified protected local file: {path}")
    return report


def context_for(root, task, state):
    experiment_id = state["experiment_id"]
    snapshot = None
    if state.get("input_sha256"):
        snapshot = task_io.load_input(root, experiment_id, state["input_sha256"])
        task = snapshot["task"]
    return {
        "task": task, "experiment_id": experiment_id,
        "task_kind": snapshot.get("kind", "training") if snapshot else state.get("kind", "training"),
        "research_goal": snapshot["goal"] if snapshot else None,
        "experiment_plan": snapshot["plan"] if snapshot else None,
        "input_path": str(root / "experiments" / experiment_id / "input.json") if snapshot else None,
        "local_experiment_dir": str(root / "experiments" / experiment_id),
        "memory_path": str(root / "memory.md"),
        "rules_path": str(root / "roles" / "AGENTS.md"),
        "protection_rules": str(root / "changelog.md") + " section 10",
        "worktree": f"{task.get('worktree_root', '')}/{experiment_id}",
        "branch": f"autoresearch/{experiment_id}",
        "run_dir": f"{task.get('run_root', '')}/{experiment_id}",
        "handoff": state.get("handoff"), "execution": state.get("execution"),
        "completed_experiments": state["completed"],
    }


def run_cycle(root, task, state, ask, probe):
    """Finish only the recorded experiment, including when resuming a legacy batch."""
    root = Path(root)
    save = lambda: write_json(root / "state.json", state)
    while state["phase"] not in {"complete", "stopped", "blocked"}:
        experiment_id = state["experiment_id"]
        directory = root / "experiments" / experiment_id
        context = context_for(root, task, state)
        kind = context["task_kind"]
        if kind == "analysis":
            validate = lambda report: validate_analysis_handoff(root, experiment_id, report)
        else:
            validate = lambda report: validate_handoff(task, experiment_id, report)
        if state["phase"] == "scientist":
            output = directory / "scientist.json"
            if output.is_file():
                report = json.loads(output.read_text())
            else:
                if state.get("agent_started"):
                    raise RuntimeError("Scientist interrupted: inspect server job and recover handoff before resuming")
                state["agent_started"] = True
                save()
                report = ask("scientist", experiment_id, context)
                validate(report)
                write_json(output, report)
            validate(report)
            state["handoff"] = report
            if report["status"] == "blocked":
                state["phase"] = "blocked"
            elif kind == "analysis":
                state["execution"] = {"phase": "finished", "kind": "analysis"}
                state["phase"] = "verifier"
            else:
                state["phase"] = "waiting"
            state.pop("agent_started", None)
            save()
        elif state["phase"] == "waiting":
            if kind != "training":
                raise ValueError("An analysis task must not wait for a training process")
            try:
                execution = probe(state["handoff"])
            except (ConnectionError, subprocess.TimeoutExpired, json.JSONDecodeError) as error:
                execution = {"phase": "unreachable", "reason": str(error)}
            state["execution"] = execution
            save()
            if execution["phase"] in {"finished", "lost"}:
                state["phase"] = "verifier"
                save()
                continue
            if time.time() - state["started_at"] > task["experiment_timeout_seconds"]:
                raise TimeoutError("Experiment wait timed out; server job was not terminated; use resume after inspection")
            print(f"{experiment_id}: {execution['phase']}", flush=True)
            time.sleep(task["poll_seconds"])
        elif state["phase"] == "verifier":
            output = directory / "verifier.json"
            report = (json.loads(output.read_text()) if output.is_file()
                      else ask("verifier", experiment_id, context))
            write_json(output, report)
            if report.get("experiment_id") != experiment_id:
                raise ValueError("Verifier experiment identity mismatch")
            if not report.get("summary") or not report.get("evidence"):
                raise ValueError("Verifier must provide a conclusion and evidence")
            if report.get("recommendation") not in {"continue", "stop"}:
                raise ValueError("Invalid verifier recommendation")
            if report.get("compliance") not in {"pass", "fail", "uncertain"} or report.get("execution") not in {"completed", "failed", "incomplete"}:
                raise ValueError("Invalid verifier outcome")
            if report["execution"] == "completed":
                if kind == "analysis":
                    validate_analysis_handoff(root, experiment_id, state["handoff"])
                    if state["handoff"]["status"] != "completed":
                        raise ValueError("Analysis did not complete")
                elif state["execution"].get("exit_code") != 0:
                    raise ValueError("Completed evaluation conflicts with observed execution status")
            commit_memory(root, report)
            if experiment_id not in state["completed"]:
                state["completed"].append(experiment_id)
            approved = report["compliance"] == "pass" and report["execution"] == "completed"
            if not approved or report["recommendation"] == "stop":
                state["phase"] = "stopped"
            else:
                state["phase"] = "complete"
            save()
        else:
            raise ValueError(f"Unknown loop phase: {state['phase']}")
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="read-only prerequisites check; no Codex calls or training")
    check.add_argument("--kind", choices=task_io.TASK_KINDS, default="training")
    start = commands.add_parser("start", help="execute the Main Agent's plan once, then exit")
    start.add_argument("--plan", required=True, type=Path, help="Markdown plan selected by the Main Agent")
    start.add_argument("--kind", choices=task_io.TASK_KINDS, default="training")
    commands.add_parser("resume", help="resume the recorded experiment without restarting training")
    configure = commands.add_parser("configure", help="save the user-confirmed goal and task updates")
    configure.add_argument("--from", dest="proposal_file", required=True, type=Path,
                           help="YAML file containing goal and task updates")
    commands.add_parser("show-task", help="read the configured goal and task; no agents or SSH")
    commands.add_parser("status", help="read the latest recorded state; no agents or SSH")
    commands.add_parser("pause", help="block new tasks; accepted work continues without interruption")
    commands.add_parser("unpause", help="allow new tasks again; does not start work or resume a Codex Goal")
    result_command = commands.add_parser("result", help="read a verifier report; no agents or SSH")
    result_command.add_argument("--experiment-id", help="defaults to the latest recorded experiment")
    args = parser.parse_args()
    if args.command in {"pause", "unpause"}:
        print(json.dumps(task_io.set_paused(ROOT, args.command == "pause"), ensure_ascii=False, indent=2))
        return
    if args.command in {"status", "result"}:
        path = ROOT / "state.json"
        state = json.loads(path.read_text()) if path.exists() else {"phase": "not_started"}
        if args.command == "status":
            output = {**state, "research_paused": task_io.is_paused(ROOT)}
        else:
            identity = args.experiment_id or state.get("experiment_id")
            if not identity:
                raise ValueError("No recorded experiment; provide --experiment-id")
            output = json.loads((task_io.experiment_dir(ROOT, identity) / "verifier.json").read_text())
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return
    task = yaml.safe_load((ROOT / "task.yaml").read_text())
    if args.command == "show-task":
        configured = bool(task.get("goal_sha256") or (ROOT / "goal.md").exists())
        goal = task_io.load_goal(ROOT, task) if configured else None
        print(json.dumps({"configured": configured, "goal": goal, "task": task,
                          "goal_path": str(ROOT / "goal.md"), "task_path": str(ROOT / "task.yaml")},
                         ensure_ascii=False, indent=2))
        return
    if args.command == "check":
        task_io.validate_config(task)
        print(json.dumps(check_setup(ROOT, task, kind=args.kind), ensure_ascii=False, indent=2))
        return
    with (ROOT / ".loop.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another local experiment state machine is already running")
        if args.command == "configure":
            proposal = yaml.safe_load(args.proposal_file.read_text(encoding="utf-8"))
            print(json.dumps(task_io.configure(ROOT, proposal), ensure_ascii=False, indent=2))
            return
        task = yaml.safe_load((ROOT / "task.yaml").read_text())
        path = ROOT / "state.json"
        previous = json.loads(path.read_text()) if path.exists() else None
        if args.command == "start":
            if task_io.is_paused(ROOT):
                raise RuntimeError("Research is paused; use unpause before submitting new work")
            if previous and previous["phase"] not in {"complete", "stopped"}:
                raise RuntimeError("An unfinished experiment exists; inspect it and use resume")
            task_io.validate_config(task)
            goal = task_io.load_goal(ROOT, task)
            plan = args.plan.read_text(encoding="utf-8")
            if not plan.strip():
                raise ValueError("Experiment plan must be non-empty")
            check_setup(ROOT, task, kind=args.kind)
            batch = datetime.now().strftime("exp_%Y%m%d_%H%M%S_%f")
            state = {"phase": "scientist", "batch": batch, "experiment_id": batch + "_001",
                     "kind": args.kind, "started_at": time.time(), "completed": []}
            with task_io.dispatch_lock(ROOT):
                if task_io.is_paused(ROOT):
                    raise RuntimeError("Research was paused before task admission")
                task_io.save_input(ROOT, state["experiment_id"], task, goal, plan, kind=args.kind)
                state["input_sha256"] = task_io.digest(
                    (ROOT / "experiments" / state["experiment_id"] / "input.json").read_text(encoding="utf-8"))
                write_json(path, state)
        else:
            if not previous:
                raise RuntimeError("No recorded experiment to resume")
            state = previous
            if state["phase"] in {"complete", "stopped", "blocked"}:
                print(json.dumps(state, ensure_ascii=False, indent=2))
                return
            if not state.get("input_sha256"):
                raise RuntimeError("Legacy unfinished experiment has no input snapshot; recover its original inputs before resuming")
            snapshot = task_io.load_input(ROOT, state["experiment_id"], state["input_sha256"])
            task = snapshot["task"]
            state["kind"] = snapshot.get("kind", "training")
            task_io.validate_config(task)
            if state.get("handoff"):
                if state["kind"] == "analysis":
                    validate_analysis_handoff(ROOT, state["experiment_id"], state["handoff"])
                else:
                    validate_handoff(task, state["experiment_id"], state["handoff"])
        result = run_cycle(
            ROOT, task, state,
            lambda role, identity, context: call_codex(ROOT, task, role, identity, context),
            lambda report: ssh_json(task, PROBE, report),
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, Exception) as error:
        raise SystemExit(f"Experiment state machine stopped locally; remote jobs were not terminated. {error}")
