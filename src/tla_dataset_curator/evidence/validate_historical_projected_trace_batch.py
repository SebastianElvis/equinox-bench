"""Validate immutable projected-trace batch snapshots and their evidence."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any


SHA256 = re.compile(r"^[0-9a-f]{64}$")


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def safe_path(root: Path, raw: Any, label: str) -> Path:
    if not isinstance(raw, str):
        raise ValueError(f"{label} path is absent")
    normalized = PurePosixPath(raw)
    if normalized.is_absolute() or ".." in normalized.parts or normalized.as_posix() != raw:
        raise ValueError(f"{label} path is unsafe")
    path = root / raw
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"{label} file is absent")
    return path


def validate_input(
    report: dict[str, Any], label: str, expected_path: str,
) -> None:
    record = report.get("inputs", {}).get(label, {})
    if record.get("path") != expected_path or not SHA256.fullmatch(str(record.get("sha256", ""))):
        raise ValueError(f"batch input snapshot is invalid: {label}")


def validate_cumulative(report: dict[str, Any], root: Path, results: list[dict[str, Any]]) -> None:
    cumulative = report.get("cumulative_audit")
    if cumulative is None:
        return
    if not isinstance(cumulative, dict):
        raise ValueError("cumulative audit is invalid")
    prior = cumulative.get("prior_batch_registry", {})
    prior_path = safe_path(root, prior.get("path"), "prior batch registry")
    if digest(prior_path.read_bytes()) != prior.get("sha256"):
        raise ValueError("prior batch registry hash drift")
    prior_ids = cumulative.get("prior_trace_basis_task_ids")
    new_ids = cumulative.get("new_trace_basis_task_ids")
    after_ids = cumulative.get("trace_basis_task_ids_after_batch")
    failed_ids = cumulative.get("failed_closed_task_ids_this_batch")
    for label, value in (("prior", prior_ids), ("new", new_ids), ("after", after_ids), ("failed", failed_ids)):
        if not isinstance(value, list) or len(value) != len(set(value)):
            raise ValueError(f"cumulative {label} task ids are invalid")
    if after_ids != [*prior_ids, *new_ids] or set(prior_ids) & set(new_ids):
        raise ValueError("cumulative trace-basis identity does not compose")
    extracted = [item["task_id"] for item in results if item.get("status") == "extracted"]
    failed = [item["task_id"] for item in results if item.get("status") == "failed_closed"]
    if new_ids != extracted or failed_ids != failed:
        raise ValueError("cumulative outcomes differ from frozen results")
    counts = cumulative.get("counts", {})
    expected = {
        "prior_trace_bases": len(prior_ids),
        "new_trace_bases": len(new_ids),
        "failed_closed_this_batch": len(failed_ids),
        "trace_bases_after_batch": len(after_ids),
        "eligible_tasks": report["summary"]["eligible_tasks"],
        "eligible_without_trace_basis": report["summary"]["eligible_tasks"] - len(after_ids),
    }
    if counts != expected:
        raise ValueError("cumulative counts do not reconcile")


def validate_historical_report(
    report: dict[str, Any], *, root: Path, report_path: Path, batch_version: str,
    runner_path: str,
) -> None:
    """Validate a batch against its committed snapshot, not today's inventory."""
    relative_report = report_path.relative_to(root).as_posix()
    committed = subprocess.run(
        ["git", "show", f"HEAD:{relative_report}"], cwd=root, check=True, capture_output=True,
    ).stdout
    frozen = json.loads(committed)
    if report != frozen:
        raise ValueError("historical batch registry differs from its committed snapshot")
    if (
        report.get("batch_version") != batch_version
        or report.get("diagnostic_only") is not True
        or report.get("official_pass", "missing") is not None
    ):
        raise ValueError("historical batch header is invalid")
    selected = report.get("selected_task_ids")
    results = report.get("results")
    ranking = report.get("ranking")
    summary = report.get("summary")
    if (
        not isinstance(selected, list) or len(selected) != len(set(selected))
        or not isinstance(results, list) or [item.get("task_id") for item in results] != selected
        or not isinstance(ranking, list) or not isinstance(summary, dict)
    ):
        raise ValueError("historical selection/results are invalid")
    ranking_ids = [item.get("task_id") for item in ranking]
    if len(ranking_ids) != len(set(ranking_ids)) or not set(selected) <= set(ranking_ids):
        raise ValueError("historical ranking identity is invalid")
    if any(
        next(item for item in ranking if item.get("task_id") == task_id).get("disposition") != "selected"
        for task_id in selected
    ):
        raise ValueError("historical selected disposition differs")
    status_counts = Counter(item.get("status") for item in results)
    if (
        summary.get("audited_tasks") != len(ranking)
        or summary.get("eligible_tasks") != sum(item.get("eligible") is True for item in ranking)
        or summary.get("selected_tasks") != len(selected)
        or summary.get("by_result") != dict(sorted(status_counts.items()))
    ):
        raise ValueError("historical summary does not reconcile")
    validate_input(report, "batch_runner", runner_path)
    validate_input(
        report, "extractor", "src/tla_dataset_curator/evidence/extract_projected_trace_basis.py"
    )
    validate_input(
        report, "projection_library", "src/tla_agent_bench/projected_trace_basis.py",
    )
    for result in results:
        if result.get("official_pass", "missing") is not None:
            raise ValueError("historical result claims official pass")
        path = result.get("evidence_path")
        if result.get("status") == "extracted":
            evidence = safe_path(root, path, f"trace evidence for {result.get('task_id')}")
            content = evidence.read_bytes()
            if digest(content) != result.get("evidence_sha256"):
                raise ValueError(f"trace evidence hash drift: {path}")
            payload = json.loads(content)
            graph = payload.get("projected_graph", {})
            exhaustion = payload.get("exhaustion", {})
            if (
                payload.get("task_id") != result.get("task_id")
                or payload.get("diagnostic_only") is not True
                or payload.get("official_pass", "missing") is not None
                or payload.get("claims", {}).get("official_benchmark_pass", "missing") is not None
                or payload.get("claims", {}).get("machine_extracted_from_exhausted_oracle_graph") is not True
                or exhaustion.get("states_left_on_queue") != 0
                or exhaustion.get("distinct_raw_states") != result.get("distinct_raw_states")
                or len(graph.get("states", [])) != result.get("projected_states")
                or len(graph.get("edges", [])) != result.get("projected_edges")
                or len(payload.get("positive_traces", [])) != result.get("positive_traces")
                or payload.get("trace_shortfall") != result.get("trace_shortfall")
            ):
                raise ValueError(f"trace evidence metadata drift: {path}")
        elif result.get("status") == "failed_closed":
            if path is not None or result.get("reason_code") is None:
                raise ValueError("failed-closed result retained evidence or lacks a reason")
        else:
            raise ValueError("historical result has an unknown status")
    validate_cumulative(report, root, results)
