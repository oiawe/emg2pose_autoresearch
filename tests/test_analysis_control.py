from contextlib import redirect_stdout
import fcntl
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

import loop
import task_io


class AnalysisControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for rel in ("AGENTS.md", "roles/AGENTS.md", "prompts/scientist.md", "prompts/verifier.md"):
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture")
        (self.root / "memory.md").write_text("# Memory\n")
        (self.root / "task.yaml").write_text("search_eval_test: false\nagent_timeout_seconds: 10\n")
        task_io.configure(self.root, {"goal": "Explain the generalization gap", "task": {}})
        self.plan = self.root / "plan.md"
        self.plan.write_text("Inspect available metadata. Do not train.")

    def command(self, *args):
        output = io.StringIO()
        with patch.object(loop, "ROOT", self.root), patch.object(sys, "argv", ["loop.py", *args]), redirect_stdout(output):
            loop.main()
        return json.loads(output.getvalue())

    def report(self, identity):
        path = self.root / "experiments" / identity / "analysis.md"
        path.write_text("Observed a coverage gap; further validation is needed.")
        return {"experiment_id": identity, "status": "completed", "report_path": str(path),
                "evidence": [str(self.plan)], "reason": None}

    def verdict(self, identity):
        return {"experiment_id": identity, "compliance": "pass", "execution": "completed",
                "summary": "Analysis supported", "evidence": [str(self.plan)],
                "memory_entry": "Verified coverage observation; no training was performed.",
                "recommendation": "continue"}

    def test_analysis_start_goes_straight_to_verifier_without_remote_preflight(self):
        calls = []
        def ask(root, task, role, identity, context):
            calls.append(role)
            self.assertEqual(context["task_kind"], "analysis")
            if role == "scientist":
                return self.report(identity)
            self.assertEqual(context["handoff"]["status"], "completed")
            self.assertNotIn("exit_code", context["execution"])
            return self.verdict(identity)
        with patch.object(loop, "call_codex", side_effect=ask), patch.object(loop, "ssh_json") as ssh, \
             patch.object(loop.shutil, "which", return_value="fake-codex"):
            result = self.command("start", "--kind", "analysis", "--plan", str(self.plan))
        self.assertEqual(calls, ["scientist", "verifier"])
        ssh.assert_not_called()
        self.assertEqual(result["phase"], "complete")
        self.assertEqual(result["kind"], "analysis")
        snapshot = task_io.load_input(self.root, result["experiment_id"])
        self.assertEqual(snapshot["kind"], "analysis")
        self.assertIn("no training was performed", (self.root / "memory.md").read_text())

    def test_analysis_resume_reuses_scientist_handoff(self):
        task_io.save_input(self.root, "a1", {"search_eval_test": False}, "Goal", "Plan", kind="analysis")
        handoff = self.report("a1")
        loop.write_json(self.root / "experiments/a1/scientist.json", handoff)
        state = {"phase": "scientist", "experiment_id": "a1", "completed": [], "agent_started": True,
                 "input_sha256": task_io.digest((self.root / "experiments/a1/input.json").read_text())}
        loop.write_json(self.root / "state.json", state)
        calls = []
        def ask(root, task, role, identity, context):
            calls.append(role)
            self.assertEqual(role, "verifier")
            return self.verdict(identity)
        with patch.object(loop, "call_codex", side_effect=ask), patch.object(loop, "ssh_json") as ssh:
            result = self.command("resume")
        self.assertEqual(result["phase"], "complete")
        self.assertEqual(calls, ["verifier"])
        ssh.assert_not_called()

    def test_analysis_completion_requires_real_owned_report_and_evidence(self):
        path = self.root / "experiments/a1/analysis.md"
        path.parent.mkdir(parents=True)
        report = {"experiment_id": "a1", "status": "completed", "report_path": str(path),
                  "evidence": [str(self.plan)], "reason": None}
        with self.assertRaisesRegex(ValueError, "report"):
            loop.validate_analysis_handoff(self.root, "a1", report)
        path.write_text("A real observation")
        loop.validate_analysis_handoff(self.root, "a1", report)
        for patch_fields in [{"evidence": []}, {"report_path": str(self.plan)}, {"status": "running"}]:
            with self.subTest(patch_fields=patch_fields), self.assertRaises(ValueError):
                loop.validate_analysis_handoff(self.root, "a1", {**report, **patch_fields})

    def test_training_report_cannot_claim_analysis_completion(self):
        with self.assertRaisesRegex(ValueError, "status"):
            loop.validate_handoff({}, "a1", {"experiment_id": "a1", "status": "completed"})

    def test_pause_is_available_while_experiment_lock_is_held(self):
        state = {"phase": "waiting", "experiment_id": "e1"}
        loop.write_json(self.root / "state.json", state)
        with (self.root / ".loop.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            paused = self.command("pause")
        self.assertTrue(paused["research_paused"])
        self.assertEqual(json.loads((self.root / "state.json").read_text()), state)
        self.assertTrue(self.command("status")["research_paused"])

    def test_pause_blocks_new_work_and_unpause_does_not_launch_anything(self):
        self.command("pause")
        with patch.object(loop, "check_setup") as check, patch.object(loop, "run_cycle") as run:
            with self.assertRaisesRegex(RuntimeError, "paused"):
                self.command("start", "--plan", str(self.plan))
            self.assertFalse(self.command("unpause")["research_paused"])
            check.assert_not_called()
            run.assert_not_called()
        self.assertFalse((self.root / "experiments").exists())

    def test_accepted_work_finishes_after_pause(self):
        task_io.save_input(self.root, "a1", {"search_eval_test": False}, "Goal", "Plan", kind="analysis")
        state = {"phase": "scientist", "experiment_id": "a1", "completed": [],
                 "input_sha256": task_io.digest((self.root / "experiments/a1/input.json").read_text())}
        calls = []
        def ask(role, identity, context):
            calls.append(role)
            if role == "scientist":
                self.command("pause")
                return self.report(identity)
            return self.verdict(identity)
        result = loop.run_cycle(self.root, {}, state, ask, lambda _: self.fail("No remote training"))
        self.assertEqual(result["phase"], "complete")
        self.assertEqual(calls, ["scientist", "verifier"])
        self.assertTrue(self.command("status")["research_paused"])

    def test_analysis_schema_does_not_request_fake_process_fields(self):
        schema = loop.role_schema("scientist", kind="analysis")
        self.assertEqual(schema["properties"]["status"]["enum"], ["completed", "blocked"])
        self.assertNotIn("pid", schema["properties"])
        self.assertIn("report_path", schema["required"])

    def test_analysis_full_fake_codex_process_exchange(self):
        for role in ("scientist", "verifier"):
            (self.root / "prompts" / (role + ".md")).write_text(role)
        fake = self.root / "codex"
        fake.write_text("#!/usr/bin/env python3\n" + '''
import json, sys
from pathlib import Path
prompt = sys.stdin.read()
role = prompt.splitlines()[0]
context = json.loads(prompt.split('Invocation context:\\n', 1)[1])
assert context['task_kind'] == 'analysis'
directory = Path(context['local_experiment_dir'])
report_path = directory / 'analysis.md'
if role == 'scientist':
    report_path.write_text('A traceable analysis result; no training performed.')
    report = dict(experiment_id=context['experiment_id'], status='completed',
                  report_path=str(report_path), evidence=[context['input_path']], reason=None)
else:
    assert report_path.is_file()
    assert 'exit_code' not in context['execution']
    report = dict(experiment_id=context['experiment_id'], compliance='pass', execution='completed',
                  summary='Analysis verified', evidence=[str(report_path)],
                  memory_entry='A verified analysis, not a model performance gain.', recommendation='continue')
schema = json.loads(Path(sys.argv[sys.argv.index('--output-schema') + 1]).read_text())
assert set(report) == set(schema['required'])
with (directory / 'calls.txt').open('a') as f:
    f.write(role + '\\n')
Path(sys.argv[sys.argv.index('--output-last-message') + 1]).write_text(json.dumps(report))
''')
        fake.chmod(0o755)
        with patch.dict(os.environ, {"PATH": str(self.root) + os.pathsep + os.environ["PATH"]}), \
             patch.object(loop, "ssh_json") as ssh:
            result = self.command("start", "--kind", "analysis", "--plan", str(self.plan))
        ssh.assert_not_called()
        directory = self.root / "experiments" / result["experiment_id"]
        self.assertEqual((directory / "calls.txt").read_text().splitlines(), ["scientist", "verifier"])
        self.assertEqual(result["phase"], "complete")

    def test_pause_does_not_interrupt_training_or_its_verifier(self):
        directory = self.root / "experiments/e1"
        directory.mkdir(parents=True)
        state = {"phase": "waiting", "experiment_id": "e1", "completed": [],
                 "handoff": {"experiment_id": "e1", "status": "running"}}
        self.command("pause")
        calls = []
        def ask(role, identity, context):
            calls.append(role)
            return self.verdict(identity)
        result = loop.run_cycle(self.root, {}, state, ask,
                                lambda _: {"phase": "finished", "exit_code": 0})
        self.assertEqual(result["phase"], "complete")
        self.assertEqual(calls, ["verifier"])
        self.assertTrue(self.command("status")["research_paused"])

    def test_pause_during_preflight_prevents_admission(self):
        def preflight(*args, **kwargs):
            self.command("pause")
        with patch.object(loop, "check_setup", side_effect=preflight), patch.object(loop, "run_cycle") as run:
            with self.assertRaisesRegex(RuntimeError, "paused"):
                self.command("start", "--plan", str(self.plan))
        run.assert_not_called()
        self.assertFalse((self.root / "experiments").exists())


if __name__ == "__main__":
    unittest.main()
