#!/usr/bin/env python3
"""Build an evidence-only semantic-readiness inventory for the task corpus."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.models import (  # noqa: E402
    CALIBRATION_REQUIRED_CHECKS,
    CalibrationDecisionRegistry,
    CalibrationPolicy,
    TaskSpec,
    UpstreamFileRole,
)
from tla_agent_bench.task_eval import TLAPLUS_TOOLS_SHA256  # noqa: E402


SLATE = ROOT / "registry" / "scored-slate.yaml"
OUTPUT = ROOT / "registry" / "semantic-readiness.yaml"
PROPERTY_AUDIT = ROOT / "registry" / "upstream-property-audit-v1.yaml"
SOURCE_DISPOSITIONS = ROOT / "registry" / "source-diagnostic-dispositions.yaml"
CALIBRATION_DECISIONS = ROOT / "registry" / "calibration-decisions.yaml"
GENERATED_AT = "2026-07-21"
EXPECTED_SCORED_TASKS = 150
EXPECTED_CORPUS_TASKS = 207
PROVISIONAL_LICENSE = "license_pending_private_calibration_only"
OPTIONAL_EVIDENCE = {
    "observable_interface": "observable-interface.yaml",
    "finite_evaluation_dossier": "finite-evaluation-dossier.yaml",
    "semantic_contract": "semantic-contract.yaml",
}
CLASS_ORDER = (
    "contract_mapping_available",
    "finite_dossier_available",
    "bounded_config_available",
    "oracle_only",
    "evidence_incomplete",
)
BLOCKER_ORDER = (
    "missing_imported_config",
    "missing_observable_interface",
    "missing_finite_evaluation_dossier",
    "missing_semantic_contract",
)
SIMPLE_REPORT = re.compile(
    r"^(?:registry/simple-evaluator-.+-v[0-9]+|"
    r"tasks/[a-z0-9-]+/source-smoke)\.json$"
)
FRONTIER_REPORT = re.compile(r"^registry/frontier-diagnostic-.+-v[0-9]+\.json$")
IDENTITY_REPORT = re.compile(
    r"^(?:registry/declared-surface-.+|"
    r"tasks/[a-z0-9-]+/exact-source-identity)\.json$"
)
TASK_MANIFEST = re.compile(r"^tasks/([a-z0-9-]+)/task\.yaml$")
GENEROUS_SIMPLE_PROFILE = {
    "kind": "upstream_artifact_smoke_diagnostic",
    "toolchain_version": "1.7.4",
    "toolchain_sha256": TLAPLUS_TOOLS_SHA256,
    "tlc_timeout_seconds_per_config": 600,
    "workers": 8,
    "max_heap_mb": 16 * 1024,
}
SIMPLE_GATE_NAMES = (
    "package",
    "sany",
    "original_tlc",
    "required_api",
    "action_coverage_observed",
    "required_action_reachability",
    "basic_non_vacuity",
)
CALIBRATION_CHECKS = CALIBRATION_REQUIRED_CHECKS


def _sha256_bytes(content: bytes) -> str:
    digest = hashlib.sha256()
    digest.update(content)
    return digest.hexdigest()


def _git_head_paths(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "HEAD"],
        cwd=root,
        text=True,
        capture_output=True,
        check=True,
    )
    return set(result.stdout.splitlines())


def _git_head_blob(root: Path, relative: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return result.stdout


def _corpus_manifest_records(head_paths: set[str]) -> list[dict[str, str]]:
    records = sorted(
        [
            {"task_id": match.group(1), "manifest_path": path}
            for path in sorted(head_paths)
            if (match := TASK_MANIFEST.fullmatch(path))
        ],
        key=lambda record: record["task_id"],
    )
    if len(records) != EXPECTED_CORPUS_TASKS:
        raise ValueError(
            f"expected {EXPECTED_CORPUS_TASKS} committed task manifests, "
            f"found {len(records)}"
        )
    return records


def _load_yaml_bytes(content: bytes, *, label: str) -> dict[str, Any]:
    payload = yaml.safe_load(content.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected a YAML mapping: {label}")
    return payload


def _validated_calibration_decisions(
    payload: dict[str, Any],
    *,
    head_paths: set[str],
    corpus_task_ids: set[str],
) -> dict[str, dict[str, Any]]:
    """Validate fail-closed curator decisions and their committed evidence."""

    registry = CalibrationDecisionRegistry.model_validate(payload)
    decisions: dict[str, dict[str, Any]] = {}
    for decision in registry.decisions:
        task_id = decision.task_id
        if task_id not in corpus_task_ids:
            raise ValueError(f"calibration decision is not in task corpus: {task_id}")
        for check_name in CALIBRATION_CHECKS:
            check = getattr(decision.checks, check_name)
            for reference in check.evidence:
                if reference.path not in head_paths:
                    raise ValueError(
                        "calibration evidence is not committed: "
                        f"{task_id} {reference.path}"
                    )
                if (
                    _sha256_bytes(_git_head_blob(ROOT, reference.path))
                    != reference.sha256
                ):
                    raise ValueError(
                        "calibration evidence hash differs: "
                        f"{task_id} {reference.path}"
                    )
        decisions[task_id] = decision.model_dump(mode="json")
    return decisions


def _load_json_bytes(content: bytes, *, label: str) -> dict[str, Any]:
    payload = json.loads(content.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected a JSON object: {label}")
    return payload


def _report_ref(path: str, content: bytes) -> dict[str, str]:
    return {"path": path, "sha256": _sha256_bytes(content)}


def _simple_reports(head_paths: set[str]) -> dict[str, list[dict[str, Any]]]:
    reports: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(item for item in head_paths if SIMPLE_REPORT.fullmatch(item)):
        content = _git_head_blob(ROOT, path)
        payload = _load_json_bytes(content, label=path)
        task_id = payload.get("task_id")
        if (
            not isinstance(task_id, str)
            or payload.get("diagnostic_only") is not True
            or payload.get("official_pass", "missing") is not None
        ):
            raise ValueError(f"invalid simple diagnostic report: {path}")
        reports.setdefault(task_id, []).append(
            {"payload": payload, "report": _report_ref(path, content)}
        )
    return reports


def _select_simple_report(
    task_id: str,
    candidates: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Prefer the task-local current report over historical registry runs."""

    local_path = f"tasks/{task_id}/source-smoke.json"
    local = [
        item for item in candidates if item["report"]["path"] == local_path
    ]
    if len(local) > 1:
        raise ValueError(f"{task_id}: duplicate task-local simple reports")
    if local:
        return local[0]
    return candidates[-1] if candidates else None


def _gate_state(value: Any) -> str:
    return "pass" if value is True else ("fail" if value is False else "not_run")


def _simple_diagnostic_outcome(
    payload: dict[str, Any] | None,
) -> dict[str, Any]:
    """Classify diagnostic evidence without making a semantic claim."""

    if payload is None:
        return {
            "state": "not_run",
            "profile": {
                "state": "missing",
                "compliant": False,
                "expected": GENEROUS_SIMPLE_PROFILE,
                "observed": None,
            },
            "reason_codes": ["report_missing"],
            "gates": {name: "not_run" for name in SIMPLE_GATE_NAMES},
        }

    toolchain = payload.get("toolchain", {})
    limits = payload.get("limits", {})
    observed_profile = {
        "kind": payload.get("kind"),
        "toolchain_version": toolchain.get("version"),
        "toolchain_sha256": toolchain.get("sha256"),
        "tlc_timeout_seconds_per_config": limits.get(
            "tlc_timeout_seconds_per_config"
        ),
        "workers": limits.get("workers"),
        "max_heap_mb": limits.get("max_heap_mb"),
    }
    profile_compliant = (
        observed_profile == GENEROUS_SIMPLE_PROFILE
        and toolchain.get("pinned") is True
        and payload.get("diagnostic_only") is True
        and payload.get("official_pass", "missing") is None
    )
    gates = payload.get("gates", {})
    gate_states = {
        name: _gate_state(gates.get(name)) for name in SIMPLE_GATE_NAMES
    }
    reasons: list[str] = []
    if not profile_compliant:
        reasons.append("profile_mismatch")
    if payload.get("artifact_validation", {}).get("valid") is not True:
        reasons.append("package_invalid")

    sany = payload.get("sany", {})
    if sany.get("timed_out") is True:
        reasons.append("sany_timeout")
    elif sany.get("passed") is not True:
        reasons.append("sany_failed")

    tlc = payload.get("tlc", [])
    if not isinstance(tlc, list) or not tlc:
        reasons.append("tlc_not_attempted")
    else:
        if any(item.get("timed_out") is True for item in tlc):
            reasons.append("tlc_timeout")
        if any(
            item.get("passed") is not True
            and item.get("timed_out") is not True
            for item in tlc
        ):
            reasons.append("tlc_nonzero")

    if gates.get("basic_non_vacuity") is False:
        reasons.append("basic_non_vacuity_failed")
    if gates.get("action_coverage_observed") is False:
        reasons.append("action_coverage_missing")
    if gates.get("required_api") is None:
        reasons.append("required_api_unavailable")
    elif gates.get("required_api") is False:
        reasons.append("required_api_mismatch")
    if gates.get("required_action_reachability") is None:
        reasons.append("required_action_reachability_not_run")
    elif gates.get("required_action_reachability") is False:
        reasons.append("required_action_reachability_failed")

    failure_reasons = {
        "package_invalid",
        "sany_timeout",
        "sany_failed",
        "tlc_timeout",
        "tlc_nonzero",
        "required_api_mismatch",
        "required_action_reachability_failed",
    }
    state = (
        "fail"
        if failure_reasons.intersection(reasons)
        else ("partial" if reasons else "pass")
    )
    return {
        "state": state,
        "profile": {
            "state": "generous_v1" if profile_compliant else "mismatch",
            "compliant": profile_compliant,
            "expected": GENEROUS_SIMPLE_PROFILE,
            "observed": observed_profile,
        },
        "reason_codes": sorted(set(reasons)),
        "gates": gate_states,
    }


def _needs_source_disposition(simple_outcome: dict[str, Any]) -> bool:
    """Return whether a diagnostic needs a source/runtime audit decision.

    Required-action reachability is an agent-facing diagnostic.  An isolated
    failure there does not mean that the pinned source or its TLC run failed.
    Keep it in the task lifecycle, but do not classify it as a source defect.
    """

    source_reasons = set(simple_outcome["reason_codes"]) - {
        "required_action_reachability_failed",
    }
    return simple_outcome["state"] == "fail" and bool(source_reasons)


def _frontier_reports(head_paths: set[str]) -> dict[str, list[dict[str, Any]]]:
    reports: dict[str, list[dict[str, Any]]] = {}
    allowed_states = {"completed", "agent_error", "infrastructure_error", "timeout"}
    for path in sorted(item for item in head_paths if FRONTIER_REPORT.fullmatch(item)):
        content = _git_head_blob(ROOT, path)
        payload = _load_json_bytes(content, label=path)
        task_id = payload.get("task_id")
        status = payload.get("status")
        raw_run = payload.get("raw_run")
        if (
            not isinstance(task_id, str)
            or status not in allowed_states
            or payload.get("kind") != "frontier_agent_diagnostic"
            or payload.get("diagnostic_only") is not True
            or payload.get("official_pass", "missing") is not None
            or not isinstance(raw_run, dict)
            or not isinstance(raw_run.get("path"), str)
            or not isinstance(raw_run.get("sha256"), str)
            or raw_run["path"] not in head_paths
            or _sha256_bytes(_git_head_blob(ROOT, raw_run["path"]))
            != raw_run["sha256"]
        ):
            raise ValueError(f"invalid frontier diagnostic report: {path}")
        reports.setdefault(task_id, []).append(
            {"payload": payload, "report": _report_ref(path, content)}
        )
    return reports


def _identity_reports(head_paths: set[str]) -> dict[str, list[dict[str, Any]]]:
    reports: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(item for item in head_paths if IDENTITY_REPORT.fullmatch(item)):
        content = _git_head_blob(ROOT, path)
        payload = _load_json_bytes(content, label=path)
        if (
            payload.get("diagnostic_only") is not True
            or payload.get("official_pass", "missing") is not None
        ):
            continue
        exact = payload.get("execution", {}).get(
            "audited_exact_config_semantics", False
        )
        tasks = payload.get("tasks", [])
        task_local = path.startswith("tasks/")
        if task_local:
            expected_task_id = path.split("/", 2)[1]
            if (
                exact is not True
                or not isinstance(tasks, list)
                or len(tasks) != 1
                or not isinstance(tasks[0], dict)
                or tasks[0].get("task_id") != expected_task_id
            ):
                raise ValueError(f"invalid task-local exact identity report: {path}")
        for task in tasks:
            if not isinstance(task, dict) or not isinstance(
                task.get("task_id"), str
            ):
                continue
            directions = task.get("directions", {})
            passed = (
                task.get("classification") == "pass"
                and task.get("semantic_pass") is True
                and task.get("semantic_equivalence_assessed") is True
                and isinstance(directions, dict)
                and set(directions)
                == {
                    "oracle_behavior_in_candidate",
                    "candidate_behavior_in_oracle",
                }
                and all(
                    isinstance(value, dict) and value.get("verdict") == "pass"
                    for value in directions.values()
                )
            )
            infrastructure = (
                task.get("classification") == "evaluator_infrastructure"
                and task.get("semantic_pass", "missing") is None
                and task.get("semantic_equivalence_assessed") is False
                and directions == {}
                and isinstance(task.get("error_code"), str)
                and task["error_code"].startswith("exact_config_")
            )
            if not passed and not infrastructure:
                continue
            reports.setdefault(task["task_id"], []).append(
                {
                    "task": task,
                    "passed": passed,
                    "exact_config_semantics": exact is True,
                    "report": _report_ref(path, content),
                }
            )
    return reports


def _tracked_optional_evidence(
    package: Path,
    task_id: str,
    head_paths: set[str],
) -> dict[str, dict[str, Any]]:
    evidence: dict[str, dict[str, Any]] = {}
    for label, filename in OPTIONAL_EVIDENCE.items():
        path = package / filename
        relative = path.relative_to(ROOT).as_posix()
        present = relative in head_paths
        if present:
            payload = _load_yaml_bytes(
                _git_head_blob(ROOT, relative),
                label=relative,
            )
            declared_task_id = payload.get("task_id")
            if declared_task_id is not None and declared_task_id != task_id:
                raise ValueError(
                    f"{task_id}: {relative} declares task_id={declared_task_id!r}"
                )
        evidence[label] = {
            "present": present,
            "path": relative if present else None,
        }
    return evidence


def _required_checks(calibration_decision: dict[str, Any] | None) -> dict[str, bool]:
    if calibration_decision is None:
        return {name: False for name in CALIBRATION_CHECKS}
    checks = calibration_decision["checks"]
    return {name: checks[name]["passed"] for name in CALIBRATION_CHECKS}


def _numeric_minimums(
    package: Path,
    head_paths: set[str],
    minimum_policy: CalibrationPolicy,
    calibration_decision: dict[str, Any] | None,
    *,
    has_liveness: bool,
) -> dict[str, Any]:
    """Track curation counts against policy floors, independent of split.

    This reads whatever private curation content is committed and otherwise
    reports zero/false rather than inferring credit that has not been earned.
    """

    def _read_yaml(relative_path: Path) -> dict[str, Any] | None:
        relative = relative_path.relative_to(ROOT).as_posix()
        if relative not in head_paths:
            return None
        return _load_yaml_bytes(_git_head_blob(ROOT, relative), label=relative)

    configurations = _read_yaml(package / "task.yaml") or {}
    kinds = {
        item.get("kind")
        for item in configurations.get("configurations", [])
        if isinstance(item, dict)
    }
    traces = _read_yaml(package / "private" / "traces.yaml") or {}
    mutants = _read_yaml(package / "private" / "mutants.yaml") or {}
    fairness = _read_yaml(package / "private" / "fairness-lassos.yaml") or {}
    witnesses = traces.get("witnesses", traces.get("traces", []))
    positive_traces = sum(
        1
        for item in witnesses
        if isinstance(item, dict)
        and item.get("kind", item.get("expected")) == "positive"
    )
    negative_traces = sum(
        1
        for item in witnesses
        if isinstance(item, dict)
        and item.get("kind", item.get("expected")) == "negative"
    )
    retained_mutants = len(mutants.get("mutants", []))
    fairness_lasso_cases = len(fairness.get("cases", []))

    return {
        "configurations_present": {
            "small": "small" in kinds,
            "medium": "medium" in kinds,
            "edge": "edge" in kinds,
        },
        "configurations_required": minimum_policy.minimum_configurations,
        "positive_traces": positive_traces,
        "positive_traces_required": minimum_policy.minimum_positive_traces,
        "negative_traces": negative_traces,
        "negative_traces_required": minimum_policy.minimum_negative_traces,
        "retained_mutants": retained_mutants,
        "retained_mutants_required": minimum_policy.minimum_retained_mutants,
        "fairness_lasso_cases": fairness_lasso_cases,
        "fairness_lasso_cases_required": (
            minimum_policy.minimum_fairness_lasso_cases if has_liveness else 0
        ),
        "independent_reviewers": (
            len(calibration_decision["reviewers"])
            if calibration_decision is not None
            else 0
        ),
        "independent_reviewers_required": (
            minimum_policy.minimum_independent_reviewers
        ),
        "blind_reconstruction_sample": bool(
            calibration_decision
            and calibration_decision["blind_reconstruction_sample"]
        ),
        "blind_reconstruction_passed": bool(
            calibration_decision
            and calibration_decision["blind_reconstruction_passed"]
        ),
    }


def _numeric_minimums_met(numeric_minimums: dict[str, Any]) -> bool:
    configs = numeric_minimums["configurations_present"]
    return (
        configs["small"]
        and configs["medium"]
        and configs["edge"]
        and numeric_minimums["positive_traces"]
        >= numeric_minimums["positive_traces_required"]
        and numeric_minimums["negative_traces"]
        >= numeric_minimums["negative_traces_required"]
        and numeric_minimums["retained_mutants"]
        >= numeric_minimums["retained_mutants_required"]
        and numeric_minimums["fairness_lasso_cases"]
        >= numeric_minimums["fairness_lasso_cases_required"]
        and numeric_minimums["independent_reviewers"]
        >= numeric_minimums["independent_reviewers_required"]
        and (
            not numeric_minimums["blind_reconstruction_sample"]
            or numeric_minimums["blind_reconstruction_passed"]
        )
    )


def _classification(
    *,
    config_count: int,
    observable: bool,
    dossier: bool,
    contract: bool,
) -> str:
    has_config = config_count > 0
    if has_config and contract:
        return "contract_mapping_available"
    if has_config and observable and dossier and not contract:
        return "finite_dossier_available"
    if has_config and not observable and not dossier and not contract:
        return "bounded_config_available"
    if not has_config and not observable and not dossier and not contract:
        return "oracle_only"
    return "evidence_incomplete"


def _next_action(classification: str) -> str:
    return {
        "contract_mapping_available": (
            "Run a deterministic semantic smoke evaluation and audit whether the "
            "contract is sufficient for candidate/oracle comparison."
        ),
        "finite_dossier_available": (
            "Author and review a candidate-to-oracle semantic contract from the "
            "existing observable interface and finite dossier."
        ),
        "bounded_config_available": (
            "Curate an observable interface and finite evaluation dossier before "
            "attempting candidate/oracle semantic comparison."
        ),
        "oracle_only": (
            "Import or derive a source-grounded finite configuration without "
            "adding protocol transition semantics."
        ),
        "evidence_incomplete": (
            "Resolve the inconsistent partial evidence set before evaluation."
        ),
    }[classification]


def _record(
    manifest_record: dict[str, Any],
    head_paths: set[str],
    simple_reports: dict[str, list[dict[str, Any]]],
    frontier_reports: dict[str, list[dict[str, Any]]],
    identity_reports: dict[str, list[dict[str, Any]]],
    property_records: dict[str, dict[str, Any]],
    source_dispositions: dict[str, dict[str, Any]],
    calibration_decisions: dict[str, dict[str, Any]],
    minimum_policy: CalibrationPolicy,
    scored_task_ids: set[str],
) -> dict[str, Any]:
    task_id = manifest_record["task_id"]
    manifest_relative = manifest_record["manifest_path"]
    if manifest_relative not in head_paths:
        raise ValueError(f"{task_id}: task manifest is not committed at HEAD")
    manifest = ROOT / manifest_relative
    task = TaskSpec.model_validate(
        _load_yaml_bytes(
            _git_head_blob(ROOT, manifest_relative),
            label=manifest_relative,
        )
    )
    if task.task_id != task_id:
        raise ValueError(f"{task_id}: corpus record and manifest task IDs differ")
    if task.source is None:
        raise ValueError(f"{task_id}: task lacks source provenance")
    package = manifest.parent

    root_matches = [
        item
        for item in task.local_files
        if item.source_id == "primary"
        and item.role == UpstreamFileRole.ROOT
        and item.upstream_path == task.source.root
    ]
    if len(root_matches) != 1:
        raise ValueError(f"{task_id}: expected one imported primary oracle root")
    root_item = root_matches[0]
    root_relative = (package / root_item.local_path).relative_to(ROOT).as_posix()
    if root_relative not in head_paths:
        raise ValueError(f"{task_id}: imported oracle root is not committed at HEAD")
    if _sha256_bytes(_git_head_blob(ROOT, root_relative)) != root_item.sha256:
        raise ValueError(f"{task_id}: committed oracle root hash differs from manifest")

    config_items = {
        item.upstream_path: item
        for item in task.local_files
        if item.source_id == "primary" and item.role == UpstreamFileRole.CONFIG
    }
    configs: list[dict[str, str]] = []
    for upstream_path in task.source.configs:
        item = config_items.get(upstream_path)
        if item is None:
            raise ValueError(f"{task_id}: declared config lacks imported evidence")
        local_relative = (package / item.local_path).relative_to(ROOT).as_posix()
        if local_relative not in head_paths:
            raise ValueError(f"{task_id}: imported config is not committed at HEAD")
        if _sha256_bytes(_git_head_blob(ROOT, local_relative)) != item.sha256:
            raise ValueError(f"{task_id}: committed config hash differs from manifest")
        configs.append(
            {
                "upstream_path": upstream_path,
                "local_path": local_relative,
                "sha256": item.sha256,
            }
        )

    optional = _tracked_optional_evidence(package, task_id, head_paths)
    observable = optional["observable_interface"]["present"]
    dossier = optional["finite_evaluation_dossier"]["present"]
    contract = optional["semantic_contract"]["present"]
    classification = _classification(
        config_count=len(configs),
        observable=observable,
        dossier=dossier,
        contract=contract,
    )
    blockers: list[str] = []
    if not configs:
        blockers.append("missing_imported_config")
    if not observable:
        blockers.append("missing_observable_interface")
    if not dossier:
        blockers.append("missing_finite_evaluation_dossier")
    if not contract:
        blockers.append("missing_semantic_contract")

    simple_candidates = simple_reports.get(task_id, [])
    simple = _select_simple_report(task_id, simple_candidates)
    simple_payload = simple["payload"] if simple is not None else None
    simple_outcome = _simple_diagnostic_outcome(simple_payload)
    simple_tlc = simple_payload.get("tlc", []) if simple_payload else []
    source_smoke_pass = bool(
        simple_payload
        and simple_payload.get("artifact_validation", {}).get("valid") is True
        and simple_payload.get("sany", {}).get("passed") is True
        and simple_tlc
        and all(item.get("passed") is True for item in simple_tlc)
    )

    frontier_candidates = frontier_reports.get(task_id, [])
    frontier_runs = [
        {
            "agent": item["payload"]["agent"],
            "model": item["payload"]["model"],
            "seed": item["payload"]["seed"],
            "status": item["payload"]["status"],
            "termination_reason": item["payload"]["termination_reason"],
            "duration_seconds": item["payload"]["duration_seconds"],
            "tokens_used": item["payload"]["tokens_used"],
            "tool_calls": item["payload"]["tool_calls"],
            "candidate_present": item["payload"]["candidate_present"],
            "report": item["report"],
        }
        for item in frontier_candidates
    ]
    frontier_state = frontier_runs[-1]["status"] if frontier_runs else "not_recorded"

    matching_identity = [
        item
        for item in identity_reports.get(task_id, [])
        if item["task"].get("source_sha256") == root_item.sha256
        and any(
            item["task"].get("config_sha256") == config["sha256"]
            for config in configs
        )
    ]
    exact_identity = next(
        (
            item
            for item in reversed(matching_identity)
            if item["exact_config_semantics"] and item["passed"]
        ),
        None,
    )
    exact_infrastructure = next(
        (
            item
            for item in reversed(matching_identity)
            if item["exact_config_semantics"] and not item["passed"]
        ),
        None,
    )
    legacy_identity = next(
        (item for item in reversed(matching_identity) if item["passed"]),
        None,
    )
    selected_identity = exact_identity or exact_infrastructure or legacy_identity
    identity_state = (
        "exact_config_pass"
        if exact_identity is not None
        else (
            "evaluator_infrastructure"
            if exact_infrastructure is not None
            else (
                "legacy_pass_needs_exact_config_review"
                if legacy_identity is not None
                else "not_run"
            )
        )
    )
    mechanical_state = (
        "exact"
        if exact_identity is not None and contract
        else ("present_unvalidated" if contract else "absent")
    )

    property_record = property_records.get(task_id)
    meaningful_property = (
        property_record is not None
        and property_record.get("classification")
        == "meaningful_property_configured"
    )
    source_disposition = source_dispositions.get(task_id)
    source_disposition_state = (
        source_disposition["disposition"] if source_disposition else "clean"
    )
    replacement_from_source = source_disposition_state in {
        "replace_source_defect",
        "tool_incompatible",
    }
    replacement_required = (
        not configs or not meaningful_property or replacement_from_source
    )
    calibration_decision = calibration_decisions.get(task_id)
    calibration_state = (
        calibration_decision["decision"]
        if calibration_decision is not None
        else "not_started"
    )
    calibration_blockers = (
        []
        if calibration_state == "accepted"
        else (
            ["calibration_rejected"]
            if calibration_state == "rejected"
            else ["missing_calibration_decision"]
        )
    )
    official_blockers = []
    if mechanical_state != "exact":
        official_blockers.append("mechanical_binding_not_exact")
    if identity_state != "exact_config_pass":
        official_blockers.append("exact_source_identity_not_passed")
    if calibration_state != "accepted":
        official_blockers.append("calibration_not_accepted")
    if replacement_required:
        official_blockers.append("replacement_required")
    if source_disposition_state == "general_adapter_pending":
        official_blockers.append("source_adapter_pending")
    elif source_disposition_state == "high_resource_retry_pending":
        official_blockers.append("source_high_resource_retry_pending")
    elif source_disposition_state == "expected_counterexample":
        official_blockers.append("expected_verdict_binding_pending")

    required_checks = _required_checks(calibration_decision)
    numeric_minimums = _numeric_minimums(
        package,
        head_paths,
        minimum_policy,
        calibration_decision,
        has_liveness=task.has_liveness,
    )
    split_assigned = task.split.value != "unassigned"
    release_ready = (
        split_assigned
        and mechanical_state == "exact"
        and identity_state == "exact_config_pass"
        and calibration_state == "accepted"
        and _numeric_minimums_met(numeric_minimums)
        and not replacement_required
    )

    return {
        "task_id": task_id,
        "split": task.split.value,
        "scored": task_id in scored_task_ids,
        "domain": task.domain.value,
        "category": task.category.value,
        "manifest_path": manifest_relative,
        "release_ready": release_ready,
        "classification": classification,
        "evidence": {
            "imported_oracle_root": {
                "present": True,
                "upstream_path": task.source.root,
                "local_path": root_relative,
                "sha256": root_item.sha256,
            },
            "imported_configs": {
                "count": len(configs),
                "files": configs,
            },
            **optional,
        },
        "semantic_blockers": blockers,
        "release_blockers": (
            ["license_pending_private_calibration_only"]
            if task.source.license.identifier == PROVISIONAL_LICENSE
            else []
        ),
        "next_action": _next_action(classification),
        "lifecycle": {
            "source_readiness": {
                "state": (
                    "runtime_verified"
                    if source_smoke_pass
                    else ("bounded_config_imported" if configs else "oracle_only")
                ),
                "meaningful_property": meaningful_property,
                "runtime_report": simple["report"] if simple is not None else None,
            },
            "simple_diagnostics": {
                "state": simple_outcome["state"],
                "diagnostic_only": True,
                "profile": simple_outcome["profile"],
                "reason_codes": simple_outcome["reason_codes"],
                "gates": simple_outcome["gates"],
                "report": simple["report"] if simple is not None else None,
            },
            "source_diagnostic_disposition": {
                "state": source_disposition_state,
                "diagnostic_only": True,
                "reason_code": (
                    source_disposition.get("reason_code")
                    if source_disposition
                    else None
                ),
                "action": (
                    source_disposition.get("action")
                    if source_disposition
                    else None
                ),
                "audit": (
                    {
                        "path": SOURCE_DISPOSITIONS.relative_to(ROOT).as_posix(),
                        "task_id": task_id,
                    }
                    if source_disposition
                    else None
                ),
            },
            "frontier_diagnostics": {
                "state": frontier_state,
                "runs": frontier_runs,
            },
            "mechanical_binding": {
                "state": mechanical_state,
                "contract": optional["semantic_contract"],
                "components": {
                    "observable_state": "present" if contract else "missing",
                    "init_next": "present" if contract else "missing",
                    "constants_and_finite_config": (
                        "present" if contract and configs else "missing"
                    ),
                    "configured_constraints": (
                        "exact" if exact_identity is not None else "needs_review"
                    ),
                },
            },
            "exact_source_identity": {
                "state": identity_state,
                "report": (
                    selected_identity["report"]
                    if selected_identity is not None
                    else None
                ),
                "directions": (
                    selected_identity["task"]["directions"]
                    if selected_identity is not None
                    else {}
                ),
                "error_code": (
                    selected_identity["task"].get("error_code")
                    if exact_infrastructure is not None
                    and selected_identity is exact_infrastructure
                    else None
                ),
            },
            "calibration": {
                "state": calibration_state,
                "decision": calibration_decision,
                "blockers": calibration_blockers,
                "required_checks": required_checks,
            },
            "numeric_minimums": numeric_minimums,
            "replacement": {
                "state": "search_required" if replacement_required else "not_needed",
                "reason_codes": [
                    *(["missing_bounded_config"] if not configs else []),
                    *(
                        ["missing_meaningful_configured_property"]
                        if not meaningful_property
                        else []
                    ),
                    *(
                        [source_disposition["reason_code"]]
                        if replacement_from_source
                        else []
                    ),
                ],
            },
            "official_score": {
                "eligible": not official_blockers,
                "blockers": official_blockers,
            },
        },
    }


def _lifecycle_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    simple_states = Counter(
        record["lifecycle"]["simple_diagnostics"]["state"]
        for record in records
    )
    simple_profiles = Counter(
        record["lifecycle"]["simple_diagnostics"]["profile"]["state"]
        for record in records
    )
    simple_reasons = Counter(
        reason
        for record in records
        for reason in record["lifecycle"]["simple_diagnostics"][
            "reason_codes"
        ]
    )
    simple_gates = {
        name: Counter(
            record["lifecycle"]["simple_diagnostics"]["gates"][name]
            for record in records
        )
        for name in SIMPLE_GATE_NAMES
    }
    return {
        "source_readiness": dict(
            sorted(
                Counter(
                    record["lifecycle"]["source_readiness"]["state"]
                    for record in records
                ).items()
            )
        ),
        "simple_diagnostics": {
            "states": dict(sorted(simple_states.items())),
            "profiles": dict(sorted(simple_profiles.items())),
            "reason_codes": dict(sorted(simple_reasons.items())),
            "gates": {
                name: dict(sorted(counts.items()))
                for name, counts in simple_gates.items()
            },
        },
        "source_diagnostic_disposition": dict(
            sorted(
                Counter(
                    record["lifecycle"]["source_diagnostic_disposition"]["state"]
                    for record in records
                ).items()
            )
        ),
        "frontier_diagnostics": dict(
            sorted(
                Counter(
                    record["lifecycle"]["frontier_diagnostics"]["state"]
                    for record in records
                ).items()
            )
        ),
        "mechanical_binding": dict(
            sorted(
                Counter(
                    record["lifecycle"]["mechanical_binding"]["state"]
                    for record in records
                ).items()
            )
        ),
        "exact_source_identity": dict(
            sorted(
                Counter(
                    record["lifecycle"]["exact_source_identity"]["state"]
                    for record in records
                ).items()
            )
        ),
        "calibration": dict(
            sorted(
                Counter(
                    record["lifecycle"]["calibration"]["state"]
                    for record in records
                ).items()
            )
        ),
        "replacement": dict(
            sorted(
                Counter(
                    record["lifecycle"]["replacement"]["state"]
                    for record in records
                ).items()
            )
        ),
        "official_eligible": sum(
            record["lifecycle"]["official_score"]["eligible"]
            for record in records
        ),
    }


def validate_inventory(data: dict[str, Any]) -> None:
    records = data["tasks"]
    task_ids = [record["task_id"] for record in records]
    if len(records) != EXPECTED_CORPUS_TASKS:
        raise ValueError(f"expected {EXPECTED_CORPUS_TASKS} task records")
    if task_ids != sorted(task_ids) or len(task_ids) != len(set(task_ids)):
        raise ValueError("task records must be uniquely sorted by task_id")
    if any(not record["evidence"]["imported_oracle_root"]["present"] for record in records):
        raise ValueError("every corpus task must have an imported oracle root")
    if sum(record["scored"] for record in records) != EXPECTED_SCORED_TASKS:
        raise ValueError("scored membership does not contain exactly 150 tasks")

    classes = Counter(record["classification"] for record in records)
    blockers = Counter(
        blocker for record in records for blocker in record["semantic_blockers"]
    )
    release_blockers = Counter(
        blocker for record in records for blocker in record["release_blockers"]
    )
    expected_summary = {
        "tasks": len(records),
        "scored_tasks": sum(record["scored"] for record in records),
        "release_ready": sum(1 for record in records if record["release_ready"]),
        "by_split": dict(
            sorted(Counter(record["split"] for record in records).items())
        ),
        "by_classification": {
            label: classes[label] for label in CLASS_ORDER if classes[label]
        },
        "semantic_blockers": {
            label: blockers[label] for label in BLOCKER_ORDER if blockers[label]
        },
        "release_blockers": dict(sorted(release_blockers.items())),
        "lifecycle": _lifecycle_summary(records),
    }
    if data["summary"] != expected_summary:
        raise ValueError("inventory summary does not match task records")


def build_inventory(root: Path = ROOT) -> dict[str, Any]:
    if root != ROOT:
        raise ValueError("alternate roots are not supported by this repository builder")
    head_paths = _git_head_paths(root)
    slate_relative = SLATE.relative_to(root).as_posix()
    if slate_relative not in head_paths:
        raise ValueError("scored slate must be committed at HEAD")
    slate_blob = _git_head_blob(root, slate_relative)
    slate = _load_yaml_bytes(slate_blob, label=slate_relative)
    slate_records = slate.get("tasks")
    if (
        not isinstance(slate_records, list)
        or len(slate_records) != EXPECTED_SCORED_TASKS
    ):
        raise ValueError("scored slate does not contain exactly 150 tasks")
    manifest_records = _corpus_manifest_records(head_paths)
    corpus_task_ids = {item["task_id"] for item in manifest_records}
    scored_task_ids = {item["task_id"] for item in slate_records}
    if len(scored_task_ids) != EXPECTED_SCORED_TASKS:
        raise ValueError("scored slate contains duplicate task IDs")
    if not scored_task_ids.issubset(corpus_task_ids):
        raise ValueError("scored slate references a task outside the corpus")
    manifest_by_id = {
        item["task_id"]: item["manifest_path"] for item in manifest_records
    }
    if any(
        item["manifest_path"] != manifest_by_id[item["task_id"]]
        for item in slate_records
    ):
        raise ValueError("scored slate manifest path differs from task corpus")
    property_relative = PROPERTY_AUDIT.relative_to(root).as_posix()
    if property_relative not in head_paths:
        raise ValueError("upstream-property audit must be committed at HEAD")
    property_blob = _git_head_blob(root, property_relative)
    property_audit = _load_yaml_bytes(property_blob, label=property_relative)
    property_records = {
        item["task_id"]: item for item in property_audit.get("tasks", [])
    }
    disposition_relative = SOURCE_DISPOSITIONS.relative_to(root).as_posix()
    if disposition_relative not in head_paths:
        raise ValueError("source diagnostic dispositions must be committed at HEAD")
    disposition_blob = _git_head_blob(root, disposition_relative)
    disposition_audit = _load_yaml_bytes(
        disposition_blob, label=disposition_relative
    )
    disposition_items = disposition_audit.get("tasks", [])
    if not isinstance(disposition_items, list):
        raise ValueError("source diagnostic disposition tasks must be a list")
    source_dispositions = {
        item["task_id"]: item for item in disposition_items
    }
    if len(source_dispositions) != len(disposition_items):
        raise ValueError("source diagnostic dispositions contain duplicate task IDs")
    calibration_relative = CALIBRATION_DECISIONS.relative_to(root).as_posix()
    if calibration_relative not in head_paths:
        raise ValueError("calibration decisions must be committed at HEAD")
    calibration_blob = _git_head_blob(root, calibration_relative)
    calibration_payload = _load_yaml_bytes(
        calibration_blob, label=calibration_relative
    )
    calibration_decisions = _validated_calibration_decisions(
        calibration_payload,
        head_paths=head_paths,
        corpus_task_ids=corpus_task_ids,
    )
    minimum_policy = CalibrationDecisionRegistry.model_validate(
        calibration_payload
    ).policy
    simple_reports = _simple_reports(head_paths)
    frontier_reports = _frontier_reports(head_paths)
    identity_reports = _identity_reports(head_paths)

    records = [
        _record(
            record,
            head_paths,
            simple_reports,
            frontier_reports,
            identity_reports,
            property_records,
            source_dispositions,
            calibration_decisions,
            minimum_policy,
            scored_task_ids,
        )
        for record in manifest_records
    ]
    source_audit_task_ids = {
        record["task_id"]
        for record in records
        if record["scored"]
        if _needs_source_disposition(
            record["lifecycle"]["simple_diagnostics"]
        )
    }
    if set(source_dispositions) != source_audit_task_ids:
        missing = sorted(source_audit_task_ids - set(source_dispositions))
        extra = sorted(set(source_dispositions) - source_audit_task_ids)
        raise ValueError(
            "source diagnostic disposition coverage differs from source/runtime "
            f"tasks: missing={missing}, extra={extra}"
        )
    classes = Counter(record["classification"] for record in records)
    blockers = Counter(
        blocker for record in records for blocker in record["semantic_blockers"]
    )
    release_blockers = Counter(
        blocker for record in records for blocker in record["release_blockers"]
    )
    data = {
        "schema_version": "3.0",
        "inventory_version": "semantic-readiness-corpus-v1",
        "generated_at": GENERATED_AT,
        "source_slate": {
            "path": slate_relative,
            "sha256": _sha256_bytes(slate_blob),
            "slate_version": slate["slate_version"],
        },
        "property_audit": {
            "path": property_relative,
            "sha256": _sha256_bytes(property_blob),
            "audit_version": property_audit["audit_version"],
        },
        "source_diagnostic_dispositions": {
            "path": disposition_relative,
            "sha256": _sha256_bytes(disposition_blob),
            "diagnostic_only": True,
        },
        "calibration_decisions": {
            "path": calibration_relative,
            "sha256": _sha256_bytes(calibration_blob),
            "accepted_requires_all_checks": True,
        },
        "policy": {
            "basis": (
                "Committed HEAD package evidence only: imported oracle root, "
                "imported declared configurations, observable interface, finite "
                "evaluation dossier, and semantic contract."
            ),
            "non_claim": (
                "Classification is evidence maturity, not proof of correctness, "
                "semantic-gate readiness, task difficulty, or official admission."
            ),
            "no_execution": (
                "The builder reads and hashes committed files; it does not run "
                "SANY, TLC, agents, or candidate/oracle comparisons."
            ),
            "calibration_rule": (
                "Artifact presence is never calibration. Exact binding requires "
                "a committed bidirectional identity report with audited exact "
                "config semantics; calibration acceptance requires a separate "
                "committed decision."
            ),
        },
        "summary": {
            "tasks": len(records),
            "scored_tasks": sum(record["scored"] for record in records),
            "release_ready": sum(1 for record in records if record["release_ready"]),
            "by_split": dict(
                sorted(Counter(record["split"] for record in records).items())
            ),
            "by_classification": {
                label: classes[label] for label in CLASS_ORDER if classes[label]
            },
            "semantic_blockers": {
                label: blockers[label] for label in BLOCKER_ORDER if blockers[label]
            },
            "release_blockers": dict(sorted(release_blockers.items())),
            "lifecycle": _lifecycle_summary(records),
        },
        "tasks": records,
    }
    validate_inventory(data)
    return data


def render_inventory(data: dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    rendered = render_inventory(build_inventory())
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
        ):
            print(
                f"semantic-readiness inventory drift: regenerate {args.output}",
                file=sys.stderr,
            )
            return 1
        print(f"semantic-readiness inventory is current: {args.output}")
        return 0
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
