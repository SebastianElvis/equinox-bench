#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import extract_projected_trace_basis as extractor  # noqa: E402


BATCH_VERSION = "projected-trace-cap2500-batch3-v1"
DEFAULT_REPORT = ROOT / "registry/projected-trace-cap2500-batch3-v1.json"
PRIOR_REPORT = ROOT / "registry/projected-trace-smallest10-batch2-v1.json"
SELECTION_LIMIT = 10
ADDITIONAL_SELECTION_LIMIT = 5
TRACE_COUNT = 20
MAX_TRACE_DEPTH = 12
MAX_STATES = 2_500
TIMEOUT_SECONDS = 120
BASE_ALREADY_TRACED = (
    "auxiliary-variable-lock",
    "byzantine-paxos-consensus",
    "spanning-algorithm-checker",
    "kame-chunk-claim-publication",
    "distributed-spanning-tree",
    "kayadb-wal-crash-recovery",
    "yoyo-election-without-pruning",
    "reusable-thread-barrier-core",
    "dining-philosophers",
    "yoyo-election-with-pruning",
    "synchronous-termination-abstraction",
    "synchronous-termination-apalache-instance",
    "chang-roberts-apalache-instance",
    "chang-roberts-ring-election-checker",
    "kame-atomic-shared-orphan-chain",
    "asyncio-lock-cancel-holder-bug",
)


def cumulative_audit(
    candidates: list[dict[str, Any]], results: list[dict[str, Any]]
) -> dict[str, Any]:
    prior_report = json.loads(PRIOR_REPORT.read_text(encoding="utf-8"))
    prior_task_ids = prior_report.get("cumulative_audit", {}).get(
        "trace_basis_task_ids_after_batch"
    )
    if not isinstance(prior_task_ids, list):
        raise ValueError("prior batch lacks a cumulative trace basis set")
    if tuple(prior_task_ids) != BASE_ALREADY_TRACED:
        raise ValueError("prior trace basis set drift")
    extracted = [
        item["task_id"] for item in results if item.get("status") == "extracted"
    ]
    failed = [
        item["task_id"] for item in results if item.get("status") == "failed_closed"
    ]
    cumulative_ids = prior_task_ids + extracted
    eligible_ids = {item["task_id"] for item in candidates if item["eligible"]}
    if not set(cumulative_ids) <= eligible_ids:
        raise ValueError("cumulative trace basis includes an ineligible task")
    return {
        "prior_batch_registry": {
            "path": "registry/projected-trace-smallest10-batch2-v1.json",
            "sha256": sha256(PRIOR_REPORT.read_bytes()),
        },
        "prior_trace_basis_task_ids": prior_task_ids,
        "new_trace_basis_task_ids": extracted,
        "failed_closed_task_ids_this_batch": failed,
        "trace_basis_task_ids_after_batch": cumulative_ids,
        "counts": {
            "eligible_tasks": len(eligible_ids),
            "prior_trace_bases": len(prior_task_ids),
            "new_trace_bases": len(extracted),
            "failed_closed_this_batch": len(failed),
            "trace_bases_after_batch": len(cumulative_ids),
            "eligible_without_trace_basis": len(eligible_ids - set(cumulative_ids)),
        },
    }


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def tracked_paths() -> set[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return {
        value.decode("utf-8")
        for value in result.stdout.split(b"\0")
        if value
    }


def committed_yaml(path: str) -> tuple[dict[str, Any], bytes]:
    content = subprocess.run(
        ["git", "show", f"HEAD:{path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    value = yaml.safe_load(content)
    if not isinstance(value, dict):
        raise ValueError(f"committed YAML is not a mapping: {path}")
    return value, content


def audit_candidates() -> list[dict[str, Any]]:
    tracked = tracked_paths()
    task_ids = sorted(
        match.group(1)
        for path in tracked
        if (
            match := re.fullmatch(
                r"breadth-tasks/([a-z0-9-]+)/semantic-contract\.yaml",
                path,
            )
        )
    )
    candidates = []
    for task_id in task_ids:
        package = f"breadth-tasks/{task_id}"
        contract_path = f"{package}/semantic-contract.yaml"
        dossier_path = f"{package}/finite-evaluation-dossier.yaml"
        interface_path = f"{package}/observable-interface.yaml"
        if dossier_path not in tracked or interface_path not in tracked:
            continue
        contract, contract_content = committed_yaml(contract_path)
        dossier, dossier_content = committed_yaml(dossier_path)
        interface, interface_content = committed_yaml(interface_path)
        if dossier.get("generation", {}).get("mode") != (
            "mechanical_exact_gold_promotion_v1"
        ):
            continue
        reason = None
        if interface.get("task_id") != task_id:
            reason = "observable_interface_task_id_mismatch"
        elif interface.get("interface", {}).get("variables") != contract.get(
            "variables"
        ):
            reason = "observable_interface_variable_mismatch"
        try:
            distinct = dossier["execution"]["directions"][
                "oracle_behavior_in_candidate"
            ]["distinct_states"]
        except (KeyError, TypeError):
            reason = "finite_dossier_missing_distinct_state_count"
            distinct = None
        if not isinstance(distinct, int) or isinstance(distinct, bool) or distinct < 1:
            reason = "finite_dossier_invalid_distinct_state_count"
        candidates.append(
            {
                "task_id": task_id,
                "eligible": reason is None,
                "reason": reason,
                "distinct_states": distinct,
                "evidence": {
                    "semantic_contract": {
                        "path": contract_path,
                        "sha256": sha256(contract_content),
                    },
                    "finite_evaluation_dossier": {
                        "path": dossier_path,
                        "sha256": sha256(dossier_content),
                    },
                    "observable_interface": {
                        "path": interface_path,
                        "sha256": sha256(interface_content),
                    },
                },
            }
        )
    candidates.sort(
        key=lambda item: (
            item["distinct_states"] if item["distinct_states"] is not None else 2**63,
            item["task_id"],
        )
    )
    return candidates


def retry_task_ids() -> list[str]:
    prior_report = json.loads(PRIOR_REPORT.read_text(encoding="utf-8"))
    results = prior_report.get("results")
    if not isinstance(results, list):
        raise ValueError("prior batch lacks task results")
    retry_ids = []
    for item in results:
        if item.get("status") != "failed_closed":
            continue
        if item.get("reason_code") != "state_limit_exceeded":
            raise ValueError("prior failed-closed task did not hit the state limit")
        if item.get("evidence_path") is not None:
            raise ValueError("prior state-limit failure retained partial evidence")
        retry_ids.append(item["task_id"])
    if len(retry_ids) != 5:
        raise ValueError("prior batch state-limit retry set drift")
    return retry_ids


def selection(candidates: list[dict[str, Any]]) -> list[str]:
    by_task_id = {item["task_id"]: item for item in candidates}
    retries = retry_task_ids()
    for task_id in retries:
        item = by_task_id.get(task_id)
        if not item or not item["eligible"] or item["distinct_states"] > MAX_STATES:
            raise ValueError(f"retry is not eligible under the new capacity: {task_id}")
    available = [
        item
        for item in candidates
        if (
            item["eligible"]
            and item["task_id"] not in BASE_ALREADY_TRACED
            and item["task_id"] not in retries
            and item["distinct_states"] <= MAX_STATES
        )
    ]
    additional = [
        item["task_id"] for item in available[:ADDITIONAL_SELECTION_LIMIT]
    ]
    selected = retries + additional
    if len(selected) > SELECTION_LIMIT:
        raise ValueError("selection exceeds the batch limit")
    return selected


def reason_code(error: Exception) -> str:
    message = str(error)
    if "timed out" in message:
        return "timeout"
    if "does not safely support" in message:
        return "unsupported_source_grounded_adapter"
    if "exceeds max_states" in message:
        return "state_limit_exceeded"
    if "TLC projected graph extraction failed" in message:
        return "tlc_execution_failed"
    if "missing or truncated" in message or "node count differs" in message:
        return "truncated_or_incomplete_graph"
    return "evidence_validation_failed"


def ranked_audit(
    candidates: list[dict[str, Any]], selected: list[str]
) -> list[dict[str, Any]]:
    selected_set = set(selected)
    ranking = []
    rank = 0
    for item in candidates:
        if item["eligible"]:
            rank += 1
        task_id = item["task_id"]
        if not item["eligible"]:
            disposition = "ineligible"
        elif task_id in BASE_ALREADY_TRACED:
            disposition = "already_traced_before_batch"
        elif task_id in selected_set:
            disposition = "selected"
        elif item["distinct_states"] > MAX_STATES:
            disposition = "not_selected_over_state_cap"
        else:
            disposition = "not_selected_by_limit"
        ranking.append(
            {
                **item,
                "rank": rank if item["eligible"] else None,
                "disposition": disposition,
            }
        )
    return ranking


def run_batch() -> dict[str, Any]:
    candidates = audit_candidates()
    selected = selection(candidates)
    results = []
    for task_id in selected:
        relative = f"trace-bases/{task_id}-small-v1.json"
        path = ROOT / relative
        try:
            payload = extractor.extract(
                task_id,
                output=path,
                trace_count=TRACE_COUNT,
                max_depth=MAX_TRACE_DEPTH,
                max_states=MAX_STATES,
                timeout_seconds=TIMEOUT_SECONDS,
            )
        except Exception as error:  # keep later independent tasks runnable
            if path.is_file() and not path.is_symlink():
                path.unlink()
            results.append(
                {
                    "task_id": task_id,
                    "status": "failed_closed",
                    "reason_code": reason_code(error),
                    "evidence_path": None,
                    "official_pass": None,
                }
            )
            continue
        results.append(
            {
                "task_id": task_id,
                "status": "extracted",
                "reason_code": None,
                "evidence_path": relative,
                "evidence_sha256": sha256(path.read_bytes()),
                "positive_traces": len(payload["positive_traces"]),
                "trace_shortfall": payload["trace_shortfall"],
                "distinct_raw_states": payload["exhaustion"][
                    "distinct_raw_states"
                ],
                "projected_states": len(payload["projected_graph"]["states"]),
                "projected_edges": len(payload["projected_graph"]["edges"]),
                "official_pass": None,
            }
        )

    ranking = ranked_audit(candidates, selected)
    counts: dict[str, int] = {}
    for result in results:
        counts[result["status"]] = counts.get(result["status"], 0) + 1
    return {
        "schema_version": "1.0",
        "batch_version": BATCH_VERSION,
        "generated_at": "2026-07-21",
        "diagnostic_only": True,
        "official_pass": None,
        "policy": {
            "committed_inputs_only": True,
            "no_hand_authored_traces": True,
            "serialize_with_host_lock": True,
            "fail_closed_individually": True,
            "selection_order": ["distinct_states", "task_id"],
            "selection_limit": SELECTION_LIMIT,
            "prior_state_limit_retry_task_ids": retry_task_ids(),
            "additional_selection_limit": ADDITIONAL_SELECTION_LIMIT,
            "additional_tasks_selected": max(0, len(selected) - len(retry_task_ids())),
            "base_already_traced": list(BASE_ALREADY_TRACED),
            "capacity_change": {
                "previous_max_raw_states": 1_000,
                "new_max_raw_states": MAX_STATES,
                "semantic_change": False,
            },
        },
        "parameters": {
            "positive_trace_target": TRACE_COUNT,
            "max_trace_depth": MAX_TRACE_DEPTH,
            "max_raw_states": MAX_STATES,
            "timeout_seconds_per_task": TIMEOUT_SECONDS,
            "seed": extractor.SEED,
            "fingerprint_polynomial_index": extractor.FP_INDEX,
            "workers": 1,
        },
        "inputs": {
            "batch_runner": {
                "path": "scripts/run_projected_trace_batch_3.py",
                "sha256": sha256(Path(__file__).read_bytes()),
            },
            "extractor": {
                "path": "scripts/extract_projected_trace_basis.py",
                "sha256": sha256((ROOT / "scripts/extract_projected_trace_basis.py").read_bytes()),
            },
            "projection_library": {
                "path": "src/tla_agent_bench/projected_trace_basis.py",
                "sha256": sha256(
                    (ROOT / "src/tla_agent_bench/projected_trace_basis.py").read_bytes()
                ),
            },
        },
        "summary": {
            "audited_tasks": len(candidates),
            "eligible_tasks": sum(item["eligible"] for item in candidates),
            "selected_tasks": len(selected),
            "by_result": dict(sorted(counts.items())),
        },
        "cumulative_audit": cumulative_audit(candidates, results),
        "selected_task_ids": selected,
        "results": results,
        "ranking": ranking,
    }


def validate_report(report: dict[str, Any]) -> None:
    candidates = audit_candidates()
    selected = selection(candidates)
    if report.get("selected_task_ids") != selected:
        raise ValueError("batch selection drift")
    if report.get("summary", {}).get("audited_tasks") != len(candidates):
        raise ValueError("batch audit count drift")
    if report.get("ranking") != ranked_audit(candidates, selected):
        raise ValueError("batch ranking or input evidence drift")
    policy = report.get("policy", {})
    expected_retries = retry_task_ids()
    if policy.get("prior_state_limit_retry_task_ids") != expected_retries:
        raise ValueError("prior state-limit retry audit drift")
    if policy.get("additional_selection_limit") != ADDITIONAL_SELECTION_LIMIT:
        raise ValueError("additional selection limit drift")
    if policy.get("additional_tasks_selected") != len(selected) - len(
        expected_retries
    ):
        raise ValueError("additional selected-task count drift")
    if policy.get("capacity_change") != {
        "previous_max_raw_states": 1_000,
        "new_max_raw_states": MAX_STATES,
        "semantic_change": False,
    }:
        raise ValueError("capacity-only change declaration drift")
    if report.get("cumulative_audit") != cumulative_audit(
        candidates, report.get("results", [])
    ):
        raise ValueError("cumulative audit drift")
    for label, path in (
        ("batch_runner", ROOT / "scripts/run_projected_trace_batch_3.py"),
        ("extractor", ROOT / "scripts/extract_projected_trace_basis.py"),
        ("projection_library", ROOT / "src/tla_agent_bench/projected_trace_basis.py"),
    ):
        if report.get("inputs", {}).get(label, {}).get("sha256") != sha256(
            path.read_bytes()
        ):
            raise ValueError(f"batch input hash drift: {label}")
    results = report.get("results")
    if not isinstance(results, list) or [item.get("task_id") for item in results] != selected:
        raise ValueError("batch results do not match selection")
    for result in results:
        path = result.get("evidence_path")
        if result.get("status") == "extracted":
            if not isinstance(path, str):
                raise ValueError("extracted result lacks evidence path")
            content = (ROOT / path).read_bytes()
            if sha256(content) != result.get("evidence_sha256"):
                raise ValueError(f"trace evidence hash drift: {path}")
            payload = json.loads(content)
            if payload.get("official_pass", "missing") is not None:
                raise ValueError(f"trace evidence claims official pass: {path}")
            if len(payload.get("positive_traces", [])) != result.get(
                "positive_traces"
            ):
                raise ValueError(f"trace count drift: {path}")
        elif path is not None:
            raise ValueError("failed-closed result must not retain evidence")


def refresh_report(report: dict[str, Any]) -> dict[str, Any]:
    candidates = audit_candidates()
    selected = selection(candidates)
    results = report.get("results")
    if not isinstance(results, list) or [item.get("task_id") for item in results] != selected:
        raise ValueError("cannot refresh a report with different task results")
    counts: dict[str, int] = {}
    for result in results:
        status = result.get("status")
        if not isinstance(status, str):
            raise ValueError("cannot refresh a result without status")
        counts[status] = counts.get(status, 0) + 1
    report["selected_task_ids"] = selected
    report["ranking"] = ranked_audit(candidates, selected)
    report["summary"] = {
        "audited_tasks": len(candidates),
        "eligible_tasks": sum(item["eligible"] for item in candidates),
        "selected_tasks": len(selected),
        "by_result": dict(sorted(counts.items())),
    }
    report["policy"]["prior_state_limit_retry_task_ids"] = retry_task_ids()
    report["policy"]["additional_selection_limit"] = ADDITIONAL_SELECTION_LIMIT
    report["policy"]["additional_tasks_selected"] = len(selected) - len(
        retry_task_ids()
    )
    report["cumulative_audit"] = cumulative_audit(candidates, results)
    report["inputs"] = {
        "batch_runner": {
            "path": "scripts/run_projected_trace_batch_3.py",
            "sha256": sha256(Path(__file__).read_bytes()),
        },
        "extractor": {
            "path": "scripts/extract_projected_trace_basis.py",
            "sha256": sha256(
                (ROOT / "scripts/extract_projected_trace_basis.py").read_bytes()
            ),
        },
        "projection_library": {
            "path": "src/tla_agent_bench/projected_trace_basis.py",
            "sha256": sha256(
                (ROOT / "src/tla_agent_bench/projected_trace_basis.py").read_bytes()
            ),
        },
    }
    validate_report(report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--refresh-report", action="store_true")
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if args.check:
        report = json.loads(output.read_text(encoding="utf-8"))
        validate_report(report)
        return 0
    if args.refresh_report:
        report = refresh_report(json.loads(output.read_text(encoding="utf-8")))
        output.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return 0
    report = run_batch()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
