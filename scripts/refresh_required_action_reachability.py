#!/usr/bin/env python3
"""Derive required-action reachability from stored exact TLC coverage."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth import BreadthTask  # noqa: E402
from tla_agent_bench.breadth_eval import (  # noqa: E402
    _imported_module_files,
    _required_action_reachability,
    _required_api_diagnostic,
)
from tla_agent_bench.io import load_model  # noqa: E402


def refresh_payload(
    payload: dict[str, Any],
    required_api: dict[str, Any],
) -> dict[str, Any]:
    """Return a source diagnostic with its stored coverage fully evaluated."""

    if payload.get("kind") != "upstream_artifact_smoke_diagnostic":
        raise ValueError("expected an upstream artifact smoke diagnostic")
    if payload.get("diagnostic_only") is not True:
        raise ValueError("source diagnostic must remain diagnostic-only")
    if payload.get("official_pass") is not None:
        raise ValueError("source diagnostic cannot contain an official pass")
    runs = payload.get("tlc")
    gates = payload.get("gates")
    if not isinstance(runs, list) or not isinstance(gates, dict):
        raise ValueError("source diagnostic lacks TLC runs or gates")

    result = copy.deepcopy(payload)
    reachability = _required_action_reachability(required_api, runs)
    result["required_api"] = required_api
    result["required_action_reachability"] = reachability
    result["gates"]["required_api"] = required_api.get("passed")
    result["gates"]["required_action_reachability"] = reachability.get(
        "passed"
    )
    result["diagnostic_passed"] = bool(
        result["gates"].get("package") is True
        and result["gates"].get("sany") is True
        and result["gates"].get("original_tlc") is True
        and required_api.get("passed") is not False
        and reachability.get("passed") is not False
    )
    return result


def _render(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def refresh_reports(
    *,
    root: Path = ROOT,
    task_ids: set[str] | None = None,
    check: bool = False,
) -> dict[str, Any]:
    slate = yaml.safe_load((root / "registry/scored-slate.yaml").read_text())
    selected = {record["task_id"] for record in slate["tasks"]}
    if task_ids is not None:
        unknown = sorted(task_ids - selected)
        if unknown:
            raise ValueError("tasks are not in the scored slate: " + ", ".join(unknown))
        selected &= task_ids

    counts: Counter[str] = Counter()
    changed: list[str] = []
    for task_id in sorted(selected):
        package = root / "breadth-tasks" / task_id
        interface_path = package / "observable-interface.yaml"
        report_path = package / "source-smoke.json"
        if not interface_path.is_file() or not report_path.is_file():
            counts["not_run"] += 1
            continue
        task = load_model(package / "breadth-task.yaml", BreadthTask)
        required_api = _required_api_diagnostic(
            task,
            package,
            _imported_module_files(task, package),
        )
        payload = json.loads(report_path.read_text(encoding="utf-8"))
        refreshed = refresh_payload(payload, required_api)
        verdict = refreshed["gates"]["required_action_reachability"]
        counts[
            "pass" if verdict is True else "fail" if verdict is False else "not_run"
        ] += 1
        rendered = _render(refreshed)
        if report_path.read_text(encoding="utf-8") != rendered:
            changed.append(report_path.relative_to(root).as_posix())
            if not check:
                report_path.write_text(rendered, encoding="utf-8")

    summary = {
        "tasks": len(selected),
        "by_gate": {
            name: counts[name] for name in ("pass", "fail", "not_run")
        },
        "changed_reports": changed,
    }
    if check and changed:
        raise ValueError(
            "required-action reachability reports are stale: "
            + ", ".join(changed)
        )
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", action="append")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    summary = refresh_reports(
        task_ids=set(args.task_id) if args.task_id else None,
        check=args.check,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
