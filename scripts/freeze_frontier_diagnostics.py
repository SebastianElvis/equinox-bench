#!/usr/bin/env python3
"""Freeze compact, hash-linked records from an early frontier-agent batch."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RESOURCE_LIMIT_TERMINATIONS = {
    "token_limit",
    "tool_call_limit",
    "wall_time",
    "wall_time_limit",
}
WALL_TIME_TERMINATIONS = {"wall_time", "wall_time_limit"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path}")
    return value


def _provider_error(trajectory: Path) -> bool:
    if not trajectory.is_file():
        return False
    text = trajectory.read_text(encoding="utf-8", errors="replace")
    return (
        '"terminal_reason":"api_error"' in text
        or '"terminal_reason": "api_error"' in text
        or "API Error:" in text
    )


def build_diagnostic(
    run: dict[str, Any],
    *,
    raw_run_path: str,
    raw_run_sha256: str,
    semantic: dict[str, Any] | None,
    semantic_path: Path | None,
    semantic_evidence_path: str | None = None,
    trajectory_path: Path,
    stderr_path: Path,
    candidate_path: Path,
) -> dict[str, Any]:
    """Build a neutral diagnostic record; it never supplies an official score."""

    task_id = run["task_id"]
    termination = run["termination_reason"]
    candidate_present = candidate_path.is_file()
    has_semantic = semantic is not None
    semantic_assessed = bool(
        semantic and semantic.get("semantic_equivalence_assessed") is True
    )
    provider_error = _provider_error(trajectory_path)
    if provider_error:
        status = "infrastructure_error"
    elif semantic_assessed:
        status = "completed"
    elif termination in WALL_TIME_TERMINATIONS:
        status = "timeout"
    elif termination in RESOURCE_LIMIT_TERMINATIONS:
        status = "agent_error"
    elif run.get("agent_completed") is True:
        status = "completed"
    else:
        status = "agent_error"

    result: dict[str, Any] = {
        "schema_version": "1.0",
        "kind": "frontier_agent_diagnostic",
        "diagnostic_only": True,
        "official_pass": None,
        "semantic_score": None,
        "semantic_equivalence_assessed": semantic_assessed,
        "task_id": task_id,
        "run_id": run["run_id"],
        "agent": run["agent"],
        "model": run["model"],
        "seed": run["run_seed"],
        "status": status,
        "termination_reason": termination,
        "duration_seconds": run["duration_seconds"],
        "tokens_used": run["tokens_used"],
        "tool_calls": run["tool_calls"],
        "usage_verified": run["usage_verified"],
        "budget_compliant": run["budget_compliant"],
        "candidate_present": candidate_present,
        "limits": run["limits"],
        "resources": run.get("docker_resources"),
        "raw_run": {"path": raw_run_path, "sha256": raw_run_sha256},
        "raw_artifacts": {
            "trajectory_sha256": _sha256(trajectory_path),
            "stderr_sha256": _sha256(stderr_path),
            "candidate_sha256": _sha256(candidate_path) if candidate_present else None,
        },
    }
    if has_semantic and semantic_path is not None:
        result["bounded_semantic_diagnostic"] = {
            "semantic_pass": semantic.get("semantic_pass"),
            "official_pass": None,
            "sha256": _sha256(semantic_path),
            "directions": {
                name: gate.get("verdict")
                for name, gate in semantic.get("gates", {}).items()
                if isinstance(gate, dict)
            },
        }
        if semantic_evidence_path is not None:
            result["bounded_semantic_diagnostic"]["path"] = semantic_evidence_path
    if status != "completed":
        if provider_error:
            failure_stage = "agent_generation"
            failure_code = "provider_api_error"
            failure_message = (
                "The provider connection closed before a candidate was produced."
            )
        elif termination in RESOURCE_LIMIT_TERMINATIONS:
            failure_stage = "resource_budget"
            failure_code = termination
            failure_message = (
                "The agent reached its resource limit before producing a "
                "semantically assessable candidate."
            )
        elif candidate_present:
            failure_stage = "candidate_build_or_semantic_evaluation"
            failure_code = "semantic_equivalence_not_assessed"
            failure_message = (
                "A candidate exists, but package/build or semantic setup did "
                "not reach an assessable behavioral verdict."
            )
        else:
            failure_stage = "agent_generation"
            failure_code = "candidate_missing_after_agent_termination"
            failure_message = "The agent stopped without producing Solution.tla."
        result["failure"] = {
            "stage": failure_stage,
            "code": failure_code,
            "message": failure_message,
        }
    return result


def freeze_run(
    run_root: Path, registry: Path, version: str
) -> tuple[Path, Path, Path | None]:
    run_path = run_root / "run.json"
    run = _read_json(run_path)
    stem = f"{run['task_id']}-{run['agent']}-seed{run['run_seed']}-{version}"
    raw_output = registry / f"frontier-raw-{stem}.json"
    diagnostic_output = registry / f"frontier-diagnostic-{stem}.json"
    semantic_source = run_root / "semantic-small.json"
    semantic_output = (
        registry / f"frontier-semantic-{stem}.json"
        if semantic_source.is_file()
        else None
    )
    for output in (raw_output, diagnostic_output, semantic_output):
        if output is None:
            continue
        if output.exists():
            raise FileExistsError(f"refusing to replace frozen evidence: {output}")

    shutil.copyfile(run_path, raw_output)
    if semantic_output is not None:
        shutil.copyfile(semantic_source, semantic_output)
    semantic = _read_json(semantic_source) if semantic_output is not None else None
    diagnostic = build_diagnostic(
        run,
        raw_run_path=raw_output.relative_to(ROOT).as_posix(),
        raw_run_sha256=_sha256(raw_output),
        semantic=semantic,
        semantic_path=semantic_output,
        semantic_evidence_path=(
            semantic_output.relative_to(ROOT).as_posix()
            if semantic_output is not None
            else None
        ),
        trajectory_path=run_root / "trajectory.jsonl",
        stderr_path=run_root / "stderr.log",
        candidate_path=run_root / "workspace/submission/Solution.tla",
    )
    diagnostic_output.write_text(
        json.dumps(diagnostic, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return raw_output, diagnostic_output, semantic_output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--version", default="v1")
    parser.add_argument("--registry", type=Path, default=ROOT / "registry")
    args = parser.parse_args()
    if not args.version.startswith("v") or not args.version[1:].isdigit():
        parser.error("--version must have the form v1")
    run_roots = sorted(path.parent for path in args.results.glob("*/run.json"))
    if not run_roots:
        parser.error("no run.json files found")
    for run_root in run_roots:
        raw, diagnostic, semantic = freeze_run(run_root, args.registry, args.version)
        print(f"wrote {raw.relative_to(ROOT)}")
        print(f"wrote {diagnostic.relative_to(ROOT)}")
        if semantic is not None:
            print(f"wrote {semantic.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
