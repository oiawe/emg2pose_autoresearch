import importlib.util
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import os
import sys
import tomllib

import task_io


ROOT = Path(__file__).resolve().parents[1]


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue((ROOT / "loop.py").is_file(), "Missing local orchestration loop")
        spec = importlib.util.spec_from_file_location("research_loop", ROOT / "loop.py")
        self.loop = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.loop)

    def test_verifier_only_commits_approved_memory_once(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            memory = root / "memory.md"
            memory.write_text("# Memory\n")
            result = {"experiment_id": "e1", "compliance": "fail", "execution": "completed",
                      "summary": "invalid", "evidence": ["config"], "memory_entry": "bad",
                      "recommendation": "stop"}
            with self.assertRaises(ValueError):
                self.loop.commit_memory(root, result)
            self.assertEqual(memory.read_text(), "# Memory\n")
            result.update(compliance="pass", memory_entry="Validated conclusion")
            self.loop.commit_memory(root, result)
            self.loop.commit_memory(root, result)
            self.assertEqual(memory.read_text().count("Validated conclusion"), 1)

    def test_handoff_requires_owned_paths_and_real_identity(self):
        task = {"project": "/project", "worktree_root": "/project/.worktrees/task", "run_root": "/project/logs"}
        report = {"experiment_id": "e1", "status": "running", "worktree": "/project/.worktrees/task/e1",
                  "branch": "autoresearch/e1", "code_commit": "a" * 40, "run_dir": "/project/logs/e1",
                  "purpose_path": "/project/.worktrees/task/e1/EXPERIMENT.md", "pid": 123,
                  "process_start_ticks": 456, "status_path": "/project/logs/e1/execution.json",
                  "result_path": "/project/logs/e1/result.json", "command": "python -m train",
                  "startup_evidence": "Supervisor and execution.json verified; data initialization pending", "reason": None}
        self.loop.validate_handoff(task, "e1", report)
        report["status_path"] = "/project/logs/other/execution.json"
        with self.assertRaises(ValueError):
            self.loop.validate_handoff(task, "e1", report)

    def test_resume_waiting_does_not_call_scientist_again(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "memory.md").write_text("# Memory\n")
            experiment = root / "experiments/e1"
            experiment.mkdir(parents=True)
            handoff = {"experiment_id": "e1", "status": "running"}
            (experiment / "scientist.json").write_text(json.dumps(handoff))
            state = {"phase": "waiting", "experiment_id": "e1", "handoff": handoff,
                     "completed": [], "started_at": 0, "batch": "test"}
            calls = []
            def ask(role, experiment_id, context):
                calls.append(role)
                return {"experiment_id": "e1", "compliance": "pass", "execution": "completed",
                        "summary": "valid", "evidence": ["result.json"], "memory_entry": "Useful result",
                        "recommendation": "continue"}
            result = self.loop.run_cycle(root, {"poll_seconds": 0, "experiment_timeout_seconds": 1},
                                         state, ask, lambda report: {"phase": "finished", "exit_code": 0})
            self.assertEqual(calls, ["verifier"])
            self.assertEqual(result["phase"], "complete")
            self.assertEqual(result["completed"], ["e1"])

    def test_finished_experiment_resume_is_a_noop(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            state = {"phase": "complete", "experiment_id": "batch_002",
                     "completed": ["batch_001", "batch_002"], "max_experiments": 5}
            result = self.loop.run_cycle(root, {}, state,
                lambda *args: self.fail("must not restart a completed experiment"),
                lambda *args: self.fail("must not probe a completed experiment"))
            self.assertEqual(result, state)
            self.assertFalse((root / "experiments").exists())

    def test_saved_verifier_report_finishes_only_current_legacy_experiment(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "memory.md").write_text("# Memory\n")
            directory = root / "experiments/batch_002"
            directory.mkdir(parents=True)
            report = {"experiment_id": "batch_002", "compliance": "pass",
                      "execution": "completed", "summary": "valid", "evidence": ["result.json"],
                      "memory_entry": "Current result", "recommendation": "continue"}
            self.loop.write_json(directory / "verifier.json", report)
            state = {"phase": "verifier", "batch": "batch", "experiment_id": "batch_002",
                     "execution": {"phase": "finished", "exit_code": 0},
                     "completed": ["batch_001"], "max_experiments": 5}
            def forbidden(*args):
                self.fail("saved report must finish this experiment without another agent")
            result = self.loop.run_cycle(root, {}, state, forbidden, forbidden)
            self.assertEqual(result["phase"], "complete")
            self.assertEqual(result["experiment_id"], "batch_002")
            self.assertEqual(result["completed"], ["batch_001", "batch_002"])
            self.assertEqual(json.loads((root / "state.json").read_text()), result)
            self.loop.run_cycle(root, {}, state, forbidden, forbidden)
            self.assertEqual((root / "memory.md").read_text().count("Current result"), 1)
            self.assertEqual([p.name for p in (root / "experiments").iterdir()], ["batch_002"])

    def test_blocked_scientist_does_not_wait_or_verify(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            directory = root / "experiments/e1"
            directory.mkdir(parents=True)
            state = {"phase": "scientist", "experiment_id": "e1", "completed": []}
            calls = []
            def ask(role, identity, context):
                calls.append(role)
                return {"experiment_id": identity, "status": "blocked", "reason": "No idle GPU"}
            result = self.loop.run_cycle(root, {}, state, ask,
                                        lambda _: self.fail("blocked experiment has no job to probe"))
            self.assertEqual(result["phase"], "blocked")
            self.assertEqual(calls, ["scientist"])

    def test_unsuccessful_verification_stops_without_memory_or_next_experiment(self):
        for compliance, execution in [("fail", "completed"), ("pass", "failed")]:
            with self.subTest(compliance=compliance, execution=execution), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                (root / "memory.md").write_text("# Memory\n")
                directory = root / "experiments/e1"
                directory.mkdir(parents=True)
                state = {"phase": "verifier", "experiment_id": "e1", "completed": [],
                         "execution": {"exit_code": 0 if execution == "completed" else 1}}
                calls = []
                def ask(role, identity, context):
                    calls.append(role)
                    return {"experiment_id": identity, "compliance": compliance,
                            "execution": execution, "summary": "not accepted", "evidence": ["log"],
                            "memory_entry": None, "recommendation": "stop"}
                result = self.loop.run_cycle(root, {}, state, ask,
                                            lambda _: self.fail("execution already ended"))
                self.assertEqual(result["phase"], "stopped")
                self.assertEqual(calls, ["verifier"])
                self.assertEqual((root / "memory.md").read_text(), "# Memory\n")

    def test_start_creates_one_experiment_without_batch_budget(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "task.yaml").write_text("search_eval_test: false\n")
            task_io.configure(root, {"goal": "Research goal", "task": {"constraints": ["Keep labels fixed"]}})
            plan = root / "proposal.md"
            plan.write_text("Investigate one specific hypothesis")
            with patch.object(self.loop, "ROOT", root), patch.object(sys, "argv", ["loop.py", "start", "--plan", str(plan)]), \
                 patch.object(self.loop, "check_setup", return_value={}), \
                 patch.object(self.loop, "run_cycle", side_effect=lambda root, task, state, *args: state) as run, \
                 redirect_stdout(io.StringIO()):
                self.loop.main()
            run.assert_called_once()
            state = json.loads((root / "state.json").read_text())
            self.assertEqual(state["phase"], "scientist")
            self.assertEqual(state["experiment_id"], state["batch"] + "_001")
            self.assertNotIn("max_experiments", state)
            snapshot = task_io.load_input(root, state["experiment_id"], state["input_sha256"])
            self.assertEqual(snapshot["goal"], "Research goal\n")
            self.assertEqual(snapshot["plan"], plan.read_text() + "\n")

    def test_start_rejects_old_multi_experiment_option(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "task.yaml").write_text("search_eval_test: false\n")
            with patch.object(self.loop, "ROOT", root), \
                 patch.object(sys, "argv", ["loop.py", "start", "--max-experiments", "5"]), \
                 patch.object(self.loop, "check_setup", return_value={}) as check, \
                 patch.object(self.loop, "run_cycle", return_value={}) as run, \
                 redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    self.loop.main()
                self.assertEqual(error.exception.code, 2)
            check.assert_not_called()
            run.assert_not_called()
            self.assertFalse((root / "state.json").exists())

    def test_start_preserves_an_unfinished_experiment(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "task.yaml").write_text("search_eval_test: false\n")
            state = {"phase": "waiting", "experiment_id": "existing"}
            self.loop.write_json(root / "state.json", state)
            with patch.object(self.loop, "ROOT", root), patch.object(sys, "argv", ["loop.py", "start", "--plan", "unused.md"]), \
                 patch.object(self.loop, "check_setup") as check, patch.object(self.loop, "run_cycle") as run:
                with self.assertRaisesRegex(RuntimeError, "unfinished"):
                    self.loop.main()
            check.assert_not_called()
            run.assert_not_called()
            self.assertEqual(json.loads((root / "state.json").read_text()), state)

    def test_start_without_configured_goal_cannot_call_agents(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "task.yaml").write_text("search_eval_test: false\n")
            plan = root / "plan.md"
            plan.write_text("A real experiment plan")
            with patch.object(self.loop, "ROOT", root), \
                 patch.object(sys, "argv", ["loop.py", "start", "--plan", str(plan)]), \
                 patch.object(self.loop, "check_setup") as check, patch.object(self.loop, "run_cycle") as run:
                with self.assertRaisesRegex(ValueError, "goal"):
                    self.loop.main()
            check.assert_not_called()
            run.assert_not_called()
            self.assertFalse((root / "state.json").exists())

    def test_start_reads_definition_after_acquiring_the_lock(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "task.yaml").write_text("search_eval_test: false\ndata_location: /old\n")
            task_io.configure(root, {"goal": "Goal", "task": {}})
            plan = root / "plan.md"
            plan.write_text("Plan")
            def concurrent_update(*args):
                task_io.configure(root, {"goal": "Goal", "task": {"data_location": "/new"}})
            with patch.object(self.loop, "ROOT", root), \
                 patch.object(sys, "argv", ["loop.py", "start", "--plan", str(plan)]), \
                 patch.object(self.loop.fcntl, "flock", side_effect=concurrent_update), \
                 patch.object(self.loop, "check_setup", return_value={}), \
                 patch.object(self.loop, "run_cycle", side_effect=lambda root, task, state, *args: state) as run, \
                 redirect_stdout(io.StringIO()):
                self.loop.main()
            self.assertEqual(run.call_args.args[1]["data_location"], "/new")

    def test_both_role_contexts_use_the_recorded_goal_constraints_and_plan(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            task = {"worktree_root": "/original/work", "run_root": "/original/logs",
                    "constraints": ["Keep labels fixed"]}
            task_io.save_input(root, "e1", task, "User-confirmed goal", "Selected experiment")
            state = {"experiment_id": "e1", "completed": [],
                     "input_sha256": task_io.digest((root / "experiments/e1/input.json").read_text())}
            for phase in ("scientist", "verifier"):
                state["phase"] = phase
                context = self.loop.context_for(root, {"worktree_root": "/wrong"}, state)
                self.assertEqual(context["research_goal"], "User-confirmed goal")
                self.assertEqual(context["experiment_plan"], "Selected experiment\n")
                self.assertEqual(context["task"]["constraints"], ["Keep labels fixed"])
                self.assertEqual(context["worktree"], "/original/work/e1")
                self.assertEqual(context["protection_rules"], str(root / "changelog.md") + " section 10")
            (root / "experiments/e1/task.md").write_text("Changed plan")
            with self.assertRaisesRegex(ValueError, "plan"):
                self.loop.context_for(root, task, state)

    def test_status_and_historical_result_are_read_only(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            directory = root / "experiments/e1"
            directory.mkdir(parents=True)
            state = {"phase": "complete", "experiment_id": "e1"}
            report = {"experiment_id": "e1", "summary": "Verified historical result"}
            self.loop.write_json(root / "state.json", state)
            self.loop.write_json(directory / "verifier.json", report)
            before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            for arguments, expected in [(["status"], {**state, "research_paused": False}),
                                        (["result", "--experiment-id", "e1"], report)]:
                output = io.StringIO()
                with patch.object(self.loop, "ROOT", root), patch.object(sys, "argv", ["loop.py", *arguments]), \
                     patch.object(self.loop, "call_codex") as codex, patch.object(self.loop, "ssh_json") as ssh, \
                     redirect_stdout(output):
                    self.loop.main()
                self.assertEqual(json.loads(output.getvalue()), expected)
                codex.assert_not_called()
                ssh.assert_not_called()
            after = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)

    def test_configure_command_reads_back_formal_definition(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "task.yaml").write_text("search_eval_test: false\n")
            proposal = root / "proposal.yaml"
            proposal.write_text("goal: Research the actual user objective\ntask:\n  constraints: [Keep labels fixed]\n")
            output = io.StringIO()
            with patch.object(self.loop, "ROOT", root), \
                 patch.object(sys, "argv", ["loop.py", "configure", "--from", str(proposal)]), redirect_stdout(output):
                self.loop.main()
            saved = json.loads(output.getvalue())
            self.assertEqual(saved["goal_path"], str(root / "goal.md"))
            self.assertEqual(saved["task"]["constraints"], ["Keep labels fixed"])
            self.assertEqual(saved["goal"], (root / "goal.md").read_text())

    def test_role_call_uses_worker_entry_and_checks_input_integrity(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "prompts").mkdir()
            (root / "prompts/scientist.md").write_text("scientist")
            task_io.save_input(root, "e1", {}, "Goal", "Plan")
            for target in ("experiments/e1/task.md", "README.md", "changelog.md"):
                with self.subTest(target=target):
                    (root / target).write_text("original")
                    def tamper(command, **kwargs):
                        self.assertEqual(command[command.index("--cd") + 1], str(root / "roles"))
                        self.assertEqual(command[command.index("--add-dir") + 1], str(root))
                        (root / target).write_text("tampered")
                        output = Path(command[command.index("--output-last-message") + 1])
                        output.write_text('{}')
                        return subprocess.CompletedProcess(command, 0)
                    with patch.object(self.loop.subprocess, "run", side_effect=tamper):
                        with self.assertRaisesRegex(RuntimeError, "protected local file"):
                            self.loop.call_codex(root, {"agent_timeout_seconds": 10, "disable_skills": False},
                                                 "scientist", "e1", {})

    def test_preflight_can_establish_a_baseline_without_an_old_comparator(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for rel in ["AGENTS.md", "roles/AGENTS.md", "memory.md", "prompts/scientist.md",
                        "prompts/verifier.md", "metadata.csv", "stats.json", "python"]:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
            task = {"search_eval_test": False, "python": str(root / "python"),
                    "normalization_stats_path": str(root / "stats.json"), "baseline_result": None,
                    "data_location": str(root), "project": str(root), "base_commit": "a" * 40}
            def run_probe(task, program, payload):
                output = io.StringIO()
                with patch.object(sys, "argv", ["probe", json.dumps(payload)]), \
                     patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                     redirect_stdout(output):
                    exec(program, {})
                return json.loads(output.getvalue())
            with patch.object(self.loop.shutil, "which", return_value="fake-codex"), \
                 patch.object(self.loop, "ssh_json", side_effect=run_probe):
                result = self.loop.check_setup(root, task)
            self.assertEqual(result["status"], "ready")
            self.assertIsNone(result["baseline_metric"])

    def test_resume_uses_snapshot_configuration_instead_of_current_defaults(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            original = {"search_eval_test": False, "data_location": "/original/data",
                        "constraints": ["Original boundary"]}
            task_io.save_input(root, "e1", original, "Original goal", "Original experiment")
            state = {"phase": "waiting", "experiment_id": "e1", "completed": [],
                     "input_sha256": task_io.digest((root / "experiments/e1/input.json").read_text())}
            self.loop.write_json(root / "state.json", state)
            (root / "task.yaml").write_text("search_eval_test: false\ndata_location: /different/data\n")
            with patch.object(self.loop, "ROOT", root), patch.object(sys, "argv", ["loop.py", "resume"]), \
                 patch.object(self.loop, "run_cycle", return_value=state) as run, redirect_stdout(io.StringIO()):
                self.loop.main()
            self.assertEqual(run.call_args.args[1], original)
            context = self.loop.context_for(root, run.call_args.args[1], state)
            self.assertEqual(context["research_goal"], "Original goal")

    def test_result_rejects_paths_outside_the_experiment_directory(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with patch.object(self.loop, "ROOT", root), \
                 patch.object(sys, "argv", ["loop.py", "result", "--experiment-id", "../outside"]):
                with self.assertRaisesRegex(ValueError, "experiment ID"):
                    self.loop.main()

    def test_interrupted_scientist_is_not_relaunched(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            state = {"phase": "scientist", "experiment_id": "e1", "agent_started": True,
                     "completed": [], "max_experiments": 1, "started_at": 0, "batch": "test"}
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                self.loop.run_cycle(root, {}, state,
                                    lambda *args: self.fail("must not relaunch scientist"), lambda _: {})

    def test_failed_codex_output_is_not_an_accepted_handoff(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "prompts").mkdir()
            (root / "prompts/scientist.md").write_text("scientist")
            def fail_after_output(command, **kwargs):
                output = Path(command[command.index("--output-last-message") + 1])
                output.write_text('{"status":"running"}')
                return subprocess.CompletedProcess(command, 1)
            with patch.object(self.loop.subprocess, "run", side_effect=fail_after_output):
                with self.assertRaises(RuntimeError):
                    self.loop.call_codex(root, {"agent_timeout_seconds": 10}, "scientist", "e1", {})
            self.assertFalse((root / "experiments/e1/scientist.json").exists())

    def test_full_cycle_with_fake_codex_and_transient_connection_failure(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "prompts").mkdir()
            (root / "prompts/scientist.md").write_text("scientist")
            (root / "prompts/verifier.md").write_text("verifier")
            (root / "memory.md").write_text("# Memory\n")
            fake = root / "codex"
            fake.write_text("#!/usr/bin/env python3\n" + '''
import json,sys
from pathlib import Path
assert not ('--sandbox' in sys.argv and '--approve-for-me' in sys.argv)
prompt=sys.stdin.read()
context=json.loads(prompt.split('Invocation context:\\n',1)[1])
role=prompt.splitlines()[0]
identity=context['experiment_id']
assert sys.argv[sys.argv.index('--cd')+1] == str(Path.cwd()/'roles')
assert context['research_goal']=='Generalization research'
assert context['experiment_plan']=='Test the selected hypothesis only.\\n'
assert context['task']['constraints']==['Do not alter labels']
assert json.loads(Path(context['input_path']).read_text())['plan']==context['experiment_plan']
with Path('role_calls.jsonl').open('a') as log:
    log.write(json.dumps([role, identity])+'\\n')
if role=='scientist':
    work=context['worktree'];run=context['run_dir']
    result=dict(experiment_id=identity,status='running',worktree=work,branch=context['branch'],
      code_commit='a'*40,run_dir=run,purpose_path=work+'/EXPERIMENT.md',pid=123,
      process_start_ticks=456,status_path=run+'/execution.json',result_path=run+'/result.json',
      command='simulated command',startup_evidence='simulated job submission',reason=None)
else:
    result=dict(experiment_id=identity,compliance='pass',execution='completed',summary='valid',
      evidence=['simulated result'],memory_entry='Verified simulation only',recommendation='continue')
schema=json.loads(Path(sys.argv[sys.argv.index('--output-schema')+1]).read_text())
assert set(result)==set(schema['required'])
Path(sys.argv[sys.argv.index('--output-last-message')+1]).write_text(json.dumps(result))
''')
            fake.chmod(0o755)
            task = {"worktree_root": "/project/.worktrees/task", "run_root": "/project/logs",
                    "agent_timeout_seconds": 10, "poll_seconds": 0, "experiment_timeout_seconds": 10,
                    "constraints": ["Do not alter labels"]}
            task_io.save_input(root, "e1", task, "Generalization research", "Test the selected hypothesis only.")
            import time
            state = {"phase": "scientist", "batch": "test", "experiment_id": "e1",
                     "completed": [], "max_experiments": 5, "started_at": time.time(),
                     "input_sha256": task_io.digest((root / "experiments/e1/input.json").read_text())}
            calls = []
            def probe(report):
                calls.append(report["experiment_id"])
                if len(calls) == 1:
                    raise ConnectionError("temporary connection failure")
                return {"phase": "finished", "exit_code": 0}
            with patch.dict(os.environ, {"PATH": str(root) + os.pathsep + os.environ["PATH"]}):
                result = self.loop.run_cycle(root, task, state,
                    lambda role, identity, context: self.loop.call_codex(root, task, role, identity, context), probe)
            self.assertEqual(result["phase"], "complete")
            self.assertEqual(result["experiment_id"], "e1")
            self.assertEqual(result["completed"], ["e1"])
            self.assertEqual([json.loads(line) for line in (root / "role_calls.jsonl").read_text().splitlines()],
                             [["scientist", "e1"], ["verifier", "e1"]])
            self.assertEqual(calls, ["e1", "e1"])
            self.assertIn("Verified simulation only", (root / "memory.md").read_text())

    def test_probe_distinguishes_reused_pid_and_finished_process(self):
        with tempfile.TemporaryDirectory() as name:
            status = Path(name) / "execution.json"
            fields = Path(f"/proc/{os.getpid()}/stat").read_text().rsplit(")", 1)[1].split()
            payload = {"experiment_id": "e1", "status_path": str(status), "pid": os.getpid(),
                       "process_start_ticks": int(fields[19])}
            def probe():
                return json.loads(subprocess.check_output(
                    [sys.executable, "-c", self.loop.PROBE, json.dumps(payload)], text=True))
            status.write_text(json.dumps(dict(payload, exit_code=None)))
            self.assertEqual(probe()["phase"], "running")
            payload["process_start_ticks"] += 1
            status.write_text(json.dumps(dict(payload, exit_code=None)))
            self.assertEqual(probe()["phase"], "lost")
            payload["pid"] = 999999999
            status.write_text(json.dumps(dict(payload, exit_code=0)))
            self.assertEqual(probe(), {"phase": "finished", "exit_code": 0})

    def test_skill_disabling_is_per_invocation_and_follows_symlinks(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            real = root / "real_skill"
            real.mkdir()
            (real / "SKILL.md").write_text("skill")
            skills = root / "skills"
            skills.mkdir()
            (skills / "linked").symlink_to(real, target_is_directory=True)
            config = root / "config.toml"
            config.write_text('model="existing"\n')
            self.assertTrue(hasattr(self.loop, "disabled_skill_arguments"), "Missing per-invocation Skills control")
            arguments = self.loop.disabled_skill_arguments(root, roots=[skills])
            entries = tomllib.loads(arguments[1])["skills"]["config"]
            self.assertIn(str(real / "SKILL.md"), {row["path"] for row in entries})
            self.assertTrue(all(row["enabled"] is False for row in entries))
            self.assertIn("skill_search", arguments)
            self.assertEqual(config.read_text(), 'model="existing"\n')


if __name__ == "__main__":
    unittest.main()
