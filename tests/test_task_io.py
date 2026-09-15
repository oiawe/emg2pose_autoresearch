import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]


class TaskIOTests(unittest.TestCase):
    def setUp(self):
        path = ROOT / "task_io.py"
        self.assertTrue(path.is_file(), "Missing fixed task-definition interface")
        spec = importlib.util.spec_from_file_location("research_task_io", path)
        self.io = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.io)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = {"task": "tracking", "search_eval_test": False,
                       "primary_metric": "val_normalized_angle", "primary_mode": "min",
                       "allowed_gpu_ids": [4, 5], "data_location": "/data/wuji2"}
        (self.root / "task.yaml").write_text(yaml.safe_dump(self.config))
        (self.root / "AGENTS.md").write_text("fixed main rules")

    def configure(self):
        return self.io.configure(self.root, {
            "goal": "改善 stage 泛化；先诊断，再选择方法。",
            "task": {"constraints": ["不得修改留出集", "保持输入语义"], "baseline_result": None},
        })

    def test_configure_writes_fixed_files_and_preserves_execution_settings(self):
        result = self.configure()
        task = yaml.safe_load((self.root / "task.yaml").read_text())
        self.assertEqual(self.io.load_goal(self.root, task), "改善 stage 泛化；先诊断，再选择方法。\n")
        self.assertEqual(task["data_location"], "/data/wuji2")
        self.assertEqual(task["constraints"], ["不得修改留出集", "保持输入语义"])
        self.assertIsNone(task["baseline_result"])
        self.assertEqual(result["goal_path"], str(self.root / "goal.md"))
        self.assertEqual(result["task_path"], str(self.root / "task.yaml"))
        self.assertEqual((self.root / "AGENTS.md").read_text(), "fixed main rules")

    def test_invalid_updates_do_not_partially_write_goal(self):
        invalid = [
            {"goal": "goal", "task": {"unknown": "value"}},
            {"goal": " ", "task": {}},
            {"goal": "goal", "task": {"search_eval_test": True}},
            {"goal": "goal", "task": {"allowed_gpu_ids": [4, 4]}},
            {"goal": "goal", "task": {"constraints": "not a list"}},
            {"goal": "goal", "task": {"primary_mode": "largest"}},
            {"goal": "goal", "task": {"reference_budget": {"max_epochs": -1}}},
            {"goal": "goal", "task": {"goal_sha256": "forged"}},
        ]
        before = (self.root / "task.yaml").read_bytes()
        for proposal in invalid:
            with self.subTest(proposal=proposal), self.assertRaises(ValueError):
                self.io.configure(self.root, proposal)
            self.assertFalse((self.root / "goal.md").exists())
            self.assertEqual((self.root / "task.yaml").read_bytes(), before)

    def test_goal_and_config_must_match(self):
        with self.assertRaisesRegex(ValueError, "goal"):
            self.io.load_goal(self.root, self.config)
        self.configure()
        task = yaml.safe_load((self.root / "task.yaml").read_text())
        (self.root / "goal.md").write_text("uncommitted changed goal")
        with self.assertRaisesRegex(ValueError, "match"):
            self.io.load_goal(self.root, task)

    def test_partial_budget_update_preserves_other_budget_fields(self):
        self.config["reference_budget"] = {"min_epochs": 100, "max_epochs": 200, "devices": 2, "seed": 42}
        (self.root / "task.yaml").write_text(yaml.safe_dump(self.config))
        result = self.io.configure(self.root, {"goal": "Goal", "task": {"reference_budget": {"max_epochs": 300}}})
        self.assertEqual(result["task"]["reference_budget"],
                         {"min_epochs": 100, "max_epochs": 300, "devices": 2, "seed": 42})

    def test_cannot_change_definition_during_an_unfinished_experiment(self):
        (self.root / "state.json").write_text(json.dumps({"phase": "waiting", "experiment_id": "e1"}))
        with self.assertRaisesRegex(RuntimeError, "unfinished"):
            self.configure()
        self.assertFalse((self.root / "goal.md").exists())

    def test_snapshot_is_fixed_and_does_not_follow_new_task_config(self):
        self.configure()
        task = yaml.safe_load((self.root / "task.yaml").read_text())
        goal = self.io.load_goal(self.root, task)
        self.io.save_input(self.root, "e1", task, goal, "Only test the selected loss hypothesis.")
        task["data_location"] = "/different/data"
        (self.root / "goal.md").write_text("different goal")
        snapshot = self.io.load_input(self.root, "e1")
        self.assertEqual(snapshot["task"]["data_location"], "/data/wuji2")
        self.assertEqual(snapshot["goal"], goal)
        self.assertEqual(snapshot["plan"], "Only test the selected loss hypothesis.\n")
        self.assertEqual((self.root / "experiments/e1/task.md").read_text(), snapshot["plan"])
        with self.assertRaises(FileExistsError):
            self.io.save_input(self.root, "e1", task, goal, "replacement")

    def test_snapshot_rejects_bad_identity_and_empty_plan(self):
        for identity, plan in [("../escape", "plan"), ("/tmp/escape", "plan"), ("e1", " ")]:
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                self.io.save_input(self.root, identity, self.config, "goal", plan)
        self.assertFalse((self.root / "experiments").exists())


if __name__ == "__main__":
    unittest.main()
