"""Canonical research definitions and immutable per-experiment inputs."""

import hashlib
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import re

import yaml


TEXT_FIELDS = {
    "task", "ssh_host", "project", "python", "base_commit", "worktree_root", "run_root",
    "data_location", "normalization_stats_path", "primary_metric",
}
TIME_FIELDS = {"agent_timeout_seconds", "experiment_timeout_seconds", "poll_seconds",
               "ssh_timeout_seconds", "main_poll_seconds"}
FIELDS = TEXT_FIELDS | TIME_FIELDS | {
    "baseline_result", "primary_mode", "reference_budget", "search_eval_test", "codex_model",
    "disable_skills", "allowed_gpu_ids", "constraints",
}
BUDGET_FIELDS = {"min_epochs", "max_epochs", "early_stopping_patience", "devices",
                 "batch_size_per_gpu", "seed"}
TASK_KINDS = ("training", "analysis")


def atomic_text(path, text):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def require_idle(root):
    path = Path(root) / "state.json"
    if path.exists():
        state = json.loads(path.read_text())
        if state.get("phase") not in {"complete", "stopped"}:
            raise RuntimeError("An unfinished experiment exists; finish or recover it before changing the task")


@contextmanager
def dispatch_lock(root):
    """Serialize admission and pause changes, never a running experiment."""
    with (Path(root) / ".control.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def is_paused(root):
    path = Path(root) / "control.json"
    if not path.exists():
        return False
    control = json.loads(path.read_text())
    if not isinstance(control, dict) or type(control.get("paused")) is not bool:
        raise ValueError("Invalid research control state")
    return control["paused"]


def set_paused(root, paused):
    with dispatch_lock(root):
        atomic_text(Path(root) / "control.json", json.dumps({"paused": paused}) + "\n")
    return {"research_paused": is_paused(root)}


def validate_config(task):
    if not isinstance(task, dict):
        raise ValueError("task must be a mapping")
    if task.get("search_eval_test") is not False:
        raise ValueError("Research searches must disable Test")
    for key, value in task.items():
        if key not in FIELDS | {"goal_sha256"}:
            raise ValueError(f"Unknown task field: {key}")
        if key in TEXT_FIELDS and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{key} must be non-empty text")
        if key in TIME_FIELDS and (type(value) not in (int, float) or not 0 < value < float("inf")):
            raise ValueError(f"{key} must be a positive finite number")
        if key in {"baseline_result", "codex_model"} and value is not None:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key} must be non-empty text or null")
        if key in {"disable_skills", "search_eval_test"} and type(value) is not bool:
            raise ValueError(f"{key} must be boolean")
        if key == "primary_mode" and value not in {"min", "max"}:
            raise ValueError("primary_mode must be min or max")
        if key == "constraints":
            if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
                raise ValueError("constraints must be a list of non-empty statements")
        if key == "allowed_gpu_ids":
            if (not isinstance(value, list) or not value
                    or any(type(v) is not int or v < 0 for v in value)
                    or len(set(value)) != len(value)):
                raise ValueError("allowed_gpu_ids must contain unique non-negative integers")
        if key == "reference_budget":
            if not isinstance(value, dict) or set(value) - BUDGET_FIELDS:
                raise ValueError("reference_budget contains unknown fields")
            for field, number in value.items():
                if type(number) is not int or number < (0 if field in {"seed", "min_epochs"} else 1):
                    raise ValueError(f"Invalid reference_budget.{field}")
            if value.get("min_epochs", 0) > value.get("max_epochs", float("inf")):
                raise ValueError("min_epochs exceeds max_epochs")


def configure(root, proposal):
    """Save an operator-approved proposal; caller holds the execution lock."""
    root = Path(root)
    if not isinstance(proposal, dict) or set(proposal) != {"goal", "task"}:
        raise ValueError("Proposal must contain exactly goal and task")
    goal = proposal["goal"]
    updates = proposal["task"]
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("goal must be non-empty text")
    if not isinstance(updates, dict) or set(updates) - FIELDS:
        raise ValueError("Unknown task update fields")
    task = yaml.safe_load((root / "task.yaml").read_text())
    if not isinstance(task, dict):
        raise ValueError("task.yaml must contain a mapping")
    updates = dict(updates)
    if isinstance(updates.get("reference_budget"), dict):
        updates["reference_budget"] = {**task.get("reference_budget", {}), **updates["reference_budget"]}
    task.update(updates)
    task.setdefault("constraints", [])
    validate_config(task)
    require_idle(root)
    goal = goal.strip() + "\n"
    task["goal_sha256"] = digest(goal)
    atomic_text(root / "goal.md", goal)
    atomic_text(root / "task.yaml", yaml.safe_dump(task, allow_unicode=True, sort_keys=False))
    saved = yaml.safe_load((root / "task.yaml").read_text())
    if saved != task or load_goal(root, saved) != goal:
        raise RuntimeError("Saved task does not match the approved proposal")
    return {"goal_path": str(root / "goal.md"), "task_path": str(root / "task.yaml"),
            "goal": goal, "task": saved}


def load_goal(root, task):
    path = Path(root) / "goal.md"
    if not path.is_file() or not task.get("goal_sha256"):
        raise ValueError("No configured goal; discuss the task and use configure first")
    goal = path.read_text(encoding="utf-8")
    if not goal.strip() or digest(goal) != task["goal_sha256"]:
        raise ValueError("goal.md and task.yaml do not match; use configure to save the confirmed definition")
    return goal


def experiment_dir(root, identity):
    if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", identity):
        raise ValueError("Invalid experiment ID")
    return Path(root) / "experiments" / identity


def save_input(root, identity, task, goal, plan, kind="training"):
    directory = experiment_dir(root, identity)
    if kind not in TASK_KINDS:
        raise ValueError("Invalid task kind")
    if not isinstance(plan, str) or not plan.strip():
        raise ValueError("Experiment plan must be non-empty")
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("Research goal must be non-empty")
    snapshot = {"experiment_id": identity, "kind": kind, "goal": goal, "task": task, "plan": plan.strip() + "\n"}
    encoded = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    directory.mkdir(parents=True, exist_ok=False)
    atomic_text(directory / "task.md", snapshot["plan"])
    atomic_text(directory / "input.json", encoded)
    return snapshot


def load_input(root, identity, expected_digest=None):
    directory = experiment_dir(root, identity)
    encoded = (directory / "input.json").read_text(encoding="utf-8")
    if expected_digest and digest(encoded) != expected_digest:
        raise ValueError("Experiment input snapshot changed")
    value = json.loads(encoded)
    if not isinstance(value, dict) or value.get("kind", "training") not in TASK_KINDS:
        raise ValueError("Invalid experiment task kind")
    if (value.get("experiment_id") != identity or not isinstance(value.get("task"), dict)
            or not isinstance(value.get("goal"), str) or not value["goal"].strip()
            or not isinstance(value.get("plan"), str) or not value["plan"].strip()):
        raise ValueError("Invalid experiment input snapshot")
    if (directory / "task.md").read_text(encoding="utf-8") != value["plan"]:
        raise ValueError("Experiment plan does not match the input snapshot")
    return value
