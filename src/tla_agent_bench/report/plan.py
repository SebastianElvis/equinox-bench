"""Mark the clean evaluation plan complete after its artifact audit passes."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _read_mapping(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected an object: {path}")
    return payload


def complete_plan(
    *,
    plan_path: Path,
    audit_path: Path,
    repository: Path,
) -> dict[str, Any]:
    """Validate the completion evidence and update the plan atomically."""

    plan = _read_mapping(plan_path)
    audit = _read_mapping(audit_path)
    if (
        audit.get("valid") is not True
        or audit.get("run_count") != plan.get("run_count")
    ):
        raise ValueError("the clean evaluation artifact audit did not pass")
    artifacts = plan.get("expected_artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("the clean evaluation plan has no artifact list")
    missing: list[str] = []
    for value in artifacts:
        if not isinstance(value, str):
            missing.append(repr(value))
            continue
        path = repository / value
        if not path.is_file():
            missing.append(value)
    if missing:
        raise ValueError(f"clean evaluation artifacts are missing: {missing}")

    plan["status"] = "complete"
    plan["completion_audit"] = audit_path.resolve().relative_to(
        repository.resolve()
    ).as_posix()
    temporary = plan_path.with_suffix(f"{plan_path.suffix}.tmp")
    temporary.write_text(
        json.dumps(plan, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(plan_path)
    return plan


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--plan",
        type=Path,
        default=Path("paper/records/clean-evaluation-plan.json"),
    )
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("paper/records/clean-evaluation-audit.json"),
    )
    parser.add_argument("--repository", type=Path, default=Path("."))


def run(args: argparse.Namespace) -> int:

    try:
        complete_plan(
            plan_path=args.plan,
            audit_path=args.audit,
            repository=args.repository,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"updated": False, "error": str(exc)}))
        return 2
    return 0
