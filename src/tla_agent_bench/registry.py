from __future__ import annotations

from collections import Counter
from pathlib import Path

from .io import load_data

EXPECTED_CATEGORIES = {
    "consensus-state-machine-replication": 20,
    "byzantine-agreement-broadcast": 12,
    "election-membership-clocks-snapshots-termination": 20,
    "transactions-storage-replication-consistency": 22,
    "reconfiguration-topology-coordination": 16,
    "mutual-exclusion-locks": 14,
    "concurrent-data-structures": 14,
    "scheduling-work-stealing-barriers": 8,
    "memory-reclamation": 8,
    "persistent-recoverable-concurrency": 6,
    "weak-memory": 6,
    "concurrent-transactions-miscellaneous": 4,
}


def validate_allocation_registry(path: Path) -> dict[str, object]:
    payload = load_data(path)
    if not isinstance(payload, dict) or not isinstance(payload.get("tasks"), list):
        raise ValueError("registry must contain a tasks list")
    tasks = payload["tasks"]
    errors: list[str] = []

    def counts(field: str) -> Counter:
        return Counter(task.get(field) or "unspecified" for task in tasks)

    if tasks and all(task.get("split") == "dev" for task in tasks):
        if len(tasks) != 30:
            errors.append(f"expected 30 development tasks, found {len(tasks)}")
        ids = [task.get("task_id") for task in tasks]
        if len(ids) != len(set(ids)):
            errors.append("task IDs are not unique")
        for task in tasks:
            missing = [
                field
                for field in (
                    "task_id",
                    "original_name",
                    "source_id",
                    "artifact_path",
                    "curator_status",
                )
                if not task.get(field)
            ]
            if missing:
                errors.append(
                    f"{task.get('task_id')} omits {', '.join(missing)}"
                )
        return {
            "valid": not errors,
            "errors": errors,
            "task_count": len(tasks),
            "split": "dev",
            "counts": {"source_id": dict(counts("source_id"))},
        }

    if "target_task_count" in payload or "requirements" in payload:
        target = payload.get("target_task_count")
        if not isinstance(target, int) or isinstance(target, bool) or target < 0:
            errors.append("target_task_count must be a nonnegative integer")
        elif len(tasks) != target:
            errors.append(
                f"pilot target: expected {target} tasks, found {len(tasks)}"
            )

        requirements = payload.get("requirements")
        if not isinstance(requirements, dict):
            errors.append("requirements must be a mapping")
            requirements = {}
        requirement_actuals = {
            "distributed_tasks": counts("domain")["distributed"],
            "concurrent_tasks": counts("domain")["concurrent"],
            "artifact_backed": counts("provenance_kind")["artifact"],
            "new_oracle": counts("provenance_kind")["new_oracle"],
            "semantic_variant": counts("provenance_kind")["semantic_variant"],
        }
        for name, expected in requirements.items():
            if name not in requirement_actuals:
                errors.append(f"unsupported pilot requirement: {name}")
                continue
            if (
                not isinstance(expected, int)
                or isinstance(expected, bool)
                or expected < 0
            ):
                errors.append(
                    f"requirement {name} must be a nonnegative integer"
                )
                continue
            actual = requirement_actuals[name]
            if actual != expected:
                errors.append(
                    f"requirement {name}: expected {expected}, found {actual}"
                )

        ids = [task.get("task_id") for task in tasks]
        if len(ids) != len(set(ids)):
            errors.append("task IDs are not unique")
        lineages = set(task.get("lineage_id") for task in tasks)
        return {
            "valid": not errors,
            "errors": errors,
            "task_count": len(tasks),
            "target_task_count": target,
            "lineage_count": len(lineages),
            "requirements": requirements,
            "requirement_counts": {
                name: requirement_actuals.get(name)
                for name in requirements
            },
            "counts": {
                field: dict(counts(field))
                for field in (
                    "domain",
                    "provenance_kind",
                    "difficulty",
                    "category",
                )
            },
        }

    if len(tasks) != 150:
        errors.append(f"expected 150 tasks, found {len(tasks)}")
    expected_simple = {
        "domain": {"distributed": 90, "concurrent": 60},
        "provenance_kind": {"artifact": 45, "new_oracle": 75, "semantic_variant": 30},
        "difficulty": {"anchor": 15, "medium": 45, "hard": 60, "expert": 30},
        "category": EXPECTED_CATEGORIES,
    }
    for field, expected in expected_simple.items():
        actual = dict(counts(field))
        if actual != expected:
            errors.append(f"{field} allocation differs: {actual}")
    for field, minimum in (
        ("has_liveness", 60),
        ("has_fault_timing_auth_or_delivery_assumption", 45),
        ("multiphase", 60),
    ):
        actual = sum(bool(task.get(field)) for task in tasks)
        if actual < minimum:
            errors.append(f"{field}: expected at least {minimum}, found {actual}")
    ids = [task.get("task_id") for task in tasks]
    if len(ids) != len(set(ids)):
        errors.append("task IDs are not unique")
    lineages = set(task.get("lineage_id") for task in tasks)
    if len(lineages) != 120:
        errors.append(f"expected 120 distinct lineages, found {len(lineages)}")
    by_id = {task.get("task_id"): task for task in tasks}
    for task in tasks:
        if task.get("provenance_kind") == "semantic_variant":
            parent = task.get("semantic_variant_of")
            if parent not in by_id:
                errors.append(f"{task.get('task_id')} has missing variant parent {parent}")
            elif by_id[parent].get("lineage_id") != task.get("lineage_id"):
                errors.append(f"{task.get('task_id')} and its parent have different lineages")
    return {
        "valid": not errors,
        "errors": errors,
        "task_count": len(tasks),
        "lineage_count": len(lineages),
        "counts": {
            field: dict(counts(field))
            for field in ("domain", "provenance_kind", "difficulty", "category")
        },
    }
