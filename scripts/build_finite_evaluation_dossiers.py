#!/usr/bin/env python3
"""Build source-grounded finite evaluation dossiers from frozen gold evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "registry/finite-evaluation-dossier-audit-v1.yaml"
GENERATOR = "scripts/build_finite_evaluation_dossiers.py"
EXPECTED_DIRECTIONS = (
    "oracle_behavior_in_candidate",
    "candidate_behavior_in_oracle",
)
Candidate = tuple[str, dict[str, Any], dict[str, Any], bytes]


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def git_paths() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return sorted(
        item.decode("utf-8")
        for item in result.stdout.split(b"\0")
        if item
    )


def git_blob(path: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"HEAD:{path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return result.stdout


def normalized_path(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a nonempty path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != value:
        raise ValueError(f"{label} must be a normalized relative path")
    return value


def mapping(value: Any, *, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a mapping")
    return value


def expected_contract(record: dict[str, Any]) -> dict[str, Any]:
    missing = [
        name
        for name in ("module_name", "constants", "variables")
        if name not in record
    ]
    if missing:
        raise ValueError(
            "gold record does not bind contract fields: " + ", ".join(missing)
        )
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "oracle_module": record["module_name"],
        "candidate_module": "Solution",
        "constants": record["constants"],
        "variables": record["variables"],
    }
    optional = (
        "parameterized_constant_arities",
        "nullary_operator_overrides",
        "module_scoped_operator_overrides",
        "config_model_values",
        "config_model_value_substitutions",
        "config_scope_constants",
        "config_scope_extends",
        "config_scope_exported_operators",
        "config_scope_operators",
        "config_scope_operator_parameters",
        "config_scope_substitutions",
        "configured_behavior_substitutions",
        "exported_operator_substitutions",
        "exported_constant_substitutions",
    )
    for key in optional:
        value = record.get(key)
        if value:
            payload[key] = value
    payload.update(
        {
            "init_operator": "Init",
            "next_operator": "Next",
            "allow_stuttering": True,
        }
    )
    for key in ("oracle_init_operator_path", "oracle_next_operator_path"):
        value = record.get(key)
        if value:
            payload[key] = value
    for key in ("oracle_state_constraints", "oracle_action_constraints"):
        value = record.get(key)
        if value:
            payload[key] = value
    return payload


def canonical_contract(value: dict[str, Any]) -> dict[str, Any]:
    """Normalize only redundant spellings of root Init and Next paths."""
    result = dict(value)
    for key, default_path in (
        ("oracle_init_operator_path", ["Init"]),
        ("oracle_next_operator_path", ["Next"]),
    ):
        if result.get(key) == default_path:
            result.pop(key)
    return result


def validate_direction(task_id: str, name: str, value: Any) -> dict[str, Any]:
    direction = mapping(value, label=f"{task_id}: {name}")
    if direction.get("verdict") != "pass":
        raise ValueError(f"{task_id}: {name} did not exhaust with verdict=pass")
    for field in ("states_generated", "distinct_states", "depth"):
        count = direction.get(field)
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ValueError(f"{task_id}: {name} has invalid {field}")
    duration = direction.get("duration_seconds")
    if not isinstance(duration, (int, float)) or isinstance(duration, bool) or duration < 0:
        raise ValueError(f"{task_id}: {name} has invalid duration_seconds")
    return {
        "verdict": "pass",
        "exhaustive": True,
        "states_generated": direction["states_generated"],
        "distinct_states": direction["distinct_states"],
        "depth": direction["depth"],
        "duration_seconds": direction["duration_seconds"],
    }


def passing_records(paths: list[str]) -> dict[str, list[Candidate]]:
    records: dict[str, list[Candidate]] = {}
    for path in paths:
        if not path.startswith("registry/") or not path.endswith(".json"):
            continue
        content = git_blob(path)
        try:
            report = json.loads(content)
        except json.JSONDecodeError:
            continue
        if not isinstance(report, dict) or not isinstance(report.get("tasks"), list):
            continue
        for value in report["tasks"]:
            if not isinstance(value, dict):
                continue
            if value.get("classification") != "pass":
                continue
            task_id = value.get("task_id")
            if isinstance(task_id, str):
                records.setdefault(task_id, []).append((path, report, value, content))
    return records


def task_local_identity_candidate(
    task_id: str, paths: set[str]
) -> Candidate | None:
    """Load the one committed task-local identity without using history as fallback."""
    path = f"breadth-tasks/{task_id}/exact-source-identity.json"
    if path not in paths:
        return None
    content = git_blob(path)
    try:
        report = mapping(json.loads(content), label=f"{task_id}: task-local identity")
    except json.JSONDecodeError as error:
        raise ValueError(f"{task_id}: task-local identity is not valid JSON") from error
    records = report.get("tasks")
    if not isinstance(records, list) or len(records) != 1:
        raise ValueError(f"{task_id}: task-local identity must contain one task")
    record = mapping(records[0], label=f"{task_id}: task-local identity task")
    if record.get("task_id") != task_id:
        raise ValueError(f"{task_id}: task-local identity names another task")
    return path, report, record, content


def existing_dossier_candidate(
    task_id: str,
    candidates: list[Candidate],
    paths: set[str],
) -> Candidate | None:
    """Resolve history only through an exact report pinned by a committed dossier."""
    path = f"breadth-tasks/{task_id}/finite-evaluation-dossier.yaml"
    if path not in paths:
        return None
    try:
        dossier = mapping(yaml.safe_load(git_blob(path)), label=f"{task_id}: dossier")
    except yaml.YAMLError as error:
        raise ValueError(f"{task_id}: committed dossier is not valid YAML") from error
    if dossier.get("task_id") != task_id or dossier.get("generation", {}).get(
        "mode"
    ) != "mechanical_exact_gold_promotion_v1":
        return None
    evidence = mapping(dossier.get("evidence"), label=f"{task_id}: dossier evidence")
    gold = mapping(
        evidence.get("gold_report"), label=f"{task_id}: dossier gold report"
    )
    report_path = normalized_path(
        gold.get("path"), label=f"{task_id}: dossier gold report path"
    )
    report_sha256 = gold.get("sha256")
    if not isinstance(report_sha256, str):
        raise ValueError(f"{task_id}: dossier gold report hash is missing")
    matches = [
        candidate
        for candidate in candidates
        if candidate[0] == report_path and sha256(candidate[3]) == report_sha256
    ]
    if len(matches) != 1:
        raise ValueError(
            f"{task_id}: dossier does not pin one valid historical gold report"
        )
    return matches[0]


def select_gold_candidate(
    task_id: str,
    historical_candidates: list[Candidate],
    paths: set[str],
) -> tuple[Candidate | None, str | None, list[str]]:
    """Select exact evidence by explicit provenance, never by arbitrary order."""
    local = task_local_identity_candidate(task_id, paths)
    available = [candidate[0] for candidate in historical_candidates]
    if local is not None:
        return local, "committed_task_local_identity", [local[0], *available]
    pinned = existing_dossier_candidate(task_id, historical_candidates, paths)
    if pinned is not None:
        return pinned, "committed_dossier_pinned_history", available
    if len(historical_candidates) == 1:
        return (
            historical_candidates[0],
            "unique_committed_registry_report",
            available,
        )
    return None, None, available


def preserved_existing_dossier(
    task_id: str,
    selected: Candidate,
    generated: dict[str, Any],
    paths: set[str],
) -> bytes | None:
    """Keep task-local evidence bytes when only runtime metadata differs."""
    path = f"breadth-tasks/{task_id}/finite-evaluation-dossier.yaml"
    if path not in paths:
        return None
    content = git_blob(path)
    try:
        existing = mapping(yaml.safe_load(content), label=f"{task_id}: dossier")
    except yaml.YAMLError as error:
        raise ValueError(f"{task_id}: committed dossier is not valid YAML") from error
    report_path, _report, _record, report_content = selected
    gold = existing.get("evidence", {}).get("gold_report", {})
    if gold.get("path") != report_path or gold.get("sha256") != sha256(report_content):
        return None

    def semantic_copy(value: dict[str, Any]) -> dict[str, Any]:
        copied = json.loads(json.dumps(value))
        execution = copied.get("execution", {})
        execution.pop("docker_image", None)
        for direction in execution.get("directions", {}).values():
            direction.pop("duration_seconds", None)
        return copied

    if semantic_copy(existing) != semantic_copy(generated):
        return None
    return content


def validate_artifact_file(
    task_id: str,
    package: str,
    item: Any,
    tracked: set[str],
) -> dict[str, Any]:
    entry = mapping(item, label=f"{task_id}: manifest local file")
    local = normalized_path(entry.get("local_path"), label=f"{task_id}: local_path")
    path = f"{package}/{local}"
    if path not in tracked:
        raise ValueError(f"{task_id}: manifest file is not committed: {path}")
    content = git_blob(path)
    expected = entry.get("sha256")
    if not isinstance(expected, str) or sha256(content) != expected:
        raise ValueError(f"{task_id}: manifest hash differs for {path}")
    return {
        "role": entry.get("role"),
        "path": path,
        "upstream_path": entry.get("upstream_path"),
        "sha256": expected,
    }


def build_dossier(
    *,
    task_id: str,
    contract_path: str,
    report_path: str,
    report: dict[str, Any],
    record: dict[str, Any],
    report_content: bytes,
    tracked: set[str],
) -> dict[str, Any]:
    if record.get("task_id") != task_id or record.get("classification") != "pass":
        raise ValueError(f"{task_id}: report does not contain a passing matching task")
    if report.get("diagnostic_only") is not True or report.get("official_pass", "missing") is not None:
        raise ValueError(f"{task_id}: report is not frozen diagnostic evidence")
    if record.get("semantic_pass") is not True or record.get("semantic_equivalence_assessed") is not True:
        raise ValueError(f"{task_id}: semantic pass/equivalence evidence is incomplete")
    if record.get("official_pass", "missing") is not None:
        raise ValueError(f"{task_id}: task record official_pass must be null")
    task_local_path = f"breadth-tasks/{task_id}/exact-source-identity.json"
    if report_path == task_local_path and report.get("execution", {}).get(
        "audited_exact_config_semantics"
    ) is not True:
        raise ValueError(f"{task_id}: task-local report lacks exact-config attestation")

    directions = mapping(record.get("directions"), label=f"{task_id}: directions")
    if set(directions) != set(EXPECTED_DIRECTIONS):
        raise ValueError(f"{task_id}: bidirectional evidence is incomplete")
    exact_directions = {
        name: validate_direction(task_id, name, directions[name])
        for name in EXPECTED_DIRECTIONS
    }

    package = f"breadth-tasks/{task_id}"
    manifest_path = f"{package}/breadth-task.yaml"
    config_path = f"{package}/semantic-small.cfg"
    if manifest_path not in tracked or config_path not in tracked:
        raise ValueError(f"{task_id}: committed manifest or semantic-small.cfg is missing")
    manifest_content = git_blob(manifest_path)
    manifest = mapping(yaml.safe_load(manifest_content), label=f"{task_id}: manifest")
    if manifest.get("task_id") != task_id:
        raise ValueError(f"{task_id}: manifest identity differs")
    contract_content = git_blob(contract_path)
    contract = mapping(yaml.safe_load(contract_content), label=f"{task_id}: contract")
    if canonical_contract(contract) != canonical_contract(expected_contract(record)):
        raise ValueError(f"{task_id}: committed contract differs from gold evidence")

    scope = mapping(record.get("scope"), label=f"{task_id}: scope")
    constants_only = scope.get("constants_only")
    if not isinstance(constants_only, str):
        raise ValueError(f"{task_id}: gold scope is missing")
    if sha256(constants_only.encode("utf-8")) != scope.get("constants_only_sha256"):
        raise ValueError(f"{task_id}: gold scope hash differs")
    expected_config = (constants_only + ("\n" if constants_only else "")).encode("utf-8")
    config_content = git_blob(config_path)
    if config_content != expected_config:
        raise ValueError(f"{task_id}: semantic-small.cfg is not the exact promoted scope")

    local_files = manifest.get("local_files")
    if not isinstance(local_files, list):
        raise ValueError(f"{task_id}: manifest local_files must be a list")
    artifact_files = [
        validate_artifact_file(task_id, package, item, tracked)
        for item in local_files
    ]
    roots = [item for item in artifact_files if item["role"] == "root"]
    configs = [item for item in artifact_files if item["role"] == "config"]
    if len(roots) != 1:
        raise ValueError(f"{task_id}: manifest must have one immutable root")
    matching_configs = [
        item
        for item in configs
        if item["path"] == f"{package}/{record.get('config_local_path')}"
        and item["sha256"] == record.get("config_sha256")
    ]
    if len(matching_configs) != 1 or roots[0]["sha256"] != record.get("source_sha256"):
        raise ValueError(f"{task_id}: gold root/config hashes differ from manifest")

    source = mapping(manifest.get("source"), label=f"{task_id}: source")
    execution = mapping(report.get("execution"), label=f"{task_id}: execution")
    timeout = execution.get("timeout_seconds_per_direction")
    if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout < 1:
        raise ValueError(f"{task_id}: exact direction timeout is not reported")
    if execution.get("network") != "none" or execution.get("sequential") is not True:
        raise ValueError(f"{task_id}: execution isolation evidence is incomplete")
    image = execution.get("docker_image")
    if not isinstance(image, str) or not image:
        raise ValueError(f"{task_id}: Docker image is not reported")

    return {
        "schema_version": "1.0",
        "artifact_kind": "finite_evaluation_dossier",
        "generation": {
            "mode": "mechanical_exact_gold_promotion_v1",
            "generator": GENERATOR,
            "no_new_execution": True,
        },
        "task_id": task_id,
        "evidence": {
            "manifest": {"path": manifest_path, "sha256": sha256(manifest_content)},
            "semantic_contract": {"path": contract_path, "sha256": sha256(contract_content)},
            "semantic_small_config": {"path": config_path, "sha256": sha256(config_content)},
            "gold_report": {
                "path": report_path,
                "sha256": sha256(report_content),
                "probe_version": report.get("probe_version"),
            },
        },
        "upstream": {
            "repository": source.get("repository"),
            "commit": source.get("commit"),
            "root": source.get("root"),
            "selected_config": record.get("config_upstream_path"),
            "artifact_files": artifact_files,
        },
        "finite_scope": {
            "config_text_sha256": sha256(config_content),
            "source_config_sha256": record.get("config_sha256"),
            "constants_only": constants_only,
        },
        "execution": {
            "docker_image": image,
            "network": "none",
            "sequential": True,
            "reported_limits": {"timeout_seconds_per_direction": timeout},
            "directions": exact_directions,
        },
        "claims": {
            "bounded_bidirectional_equivalence": True,
            "unbounded_equivalence": False,
            "official_benchmark_pass": None,
        },
    }


def build() -> tuple[dict[str, Any], dict[str, bytes]]:
    paths = git_paths()
    tracked = set(paths)
    contracts = [
        path
        for path in paths
        if re.fullmatch(r"breadth-tasks/[a-z0-9-]+/semantic-contract\.yaml", path)
    ]
    evidence = passing_records(paths)
    dossiers: dict[str, bytes] = {}
    tasks = []
    counts: dict[str, int] = {}
    for contract_path in contracts:
        task_id = contract_path.split("/")[1]
        historical_candidates = evidence.get(task_id, [])
        available_reports: list[str] = []
        selected: Candidate | None = None
        selection_basis: str | None = None
        selection_error: ValueError | None = None
        try:
            selected, selection_basis, available_reports = select_gold_candidate(
                task_id, historical_candidates, tracked
            )
        except ValueError as error:
            selection_error = error

        if selection_error is not None:
            status = "rejected_non_exact_evidence"
            detail = str(selection_error)
        elif selected is None and not historical_candidates:
            status = "missing_passing_gold_evidence"
            detail = "no committed passing bidirectional gold record"
        elif selected is None:
            status = "ambiguous_passing_gold_evidence"
            detail = f"{len(historical_candidates)} committed passing gold records"
        else:
            report_path, report, record, report_content = selected
            try:
                dossier = build_dossier(
                    task_id=task_id,
                    contract_path=contract_path,
                    report_path=report_path,
                    report=report,
                    record=record,
                    report_content=report_content,
                    tracked=tracked,
                )
            except ValueError as error:
                status = "rejected_non_exact_evidence"
                detail = str(error)
            else:
                status = "generated_exact_dossier"
                detail = "exact committed contract, scope, artifact hashes, and bidirectional pass"
                dossier_path = f"breadth-tasks/{task_id}/finite-evaluation-dossier.yaml"
                preserved = preserved_existing_dossier(
                    task_id, selected, dossier, tracked
                )
                dossiers[dossier_path] = preserved or yaml.safe_dump(
                    dossier, sort_keys=False
                ).encode("utf-8")
        counts[status] = counts.get(status, 0) + 1
        item = {"task_id": task_id, "status": status, "detail": detail}
        if available_reports:
            item["gold_reports"] = list(dict.fromkeys(available_reports))
        if selected is not None:
            item["selected_gold_report"] = selected[0]
            item["selection_basis"] = selection_basis
        tasks.append(item)

    audit = {
        "schema_version": "1.0",
        "audit_version": "finite-evaluation-dossiers-v1",
        "generated_at": "2026-07-21",
        "policy": {
            "committed_head_inputs_only": True,
            "require_exact_semantic_contract": True,
            "require_exact_promoted_scope_bytes": True,
            "require_immutable_manifest_hashes": True,
            "require_unique_bidirectional_exhaustive_pass": True,
            "prefer_committed_task_local_identity": True,
            "historical_fallback_requires_committed_dossier_pin": True,
            "preserve_task_evidence_when_only_runtime_metadata_differs": True,
            "invented_scope_or_runtime": False,
        },
        "summary": {
            "semantic_contract_tasks": len(contracts),
            "generated_dossiers": len(dossiers),
            "by_status": dict(sorted(counts.items())),
        },
        "tasks": tasks,
    }
    return audit, dossiers


def rendered_outputs() -> dict[str, bytes]:
    audit, dossiers = build()
    return {
        AUDIT.relative_to(ROOT).as_posix(): yaml.safe_dump(audit, sort_keys=False).encode("utf-8"),
        **dossiers,
    }


def committed_generated_dossiers() -> set[str]:
    generated = set()
    for path in git_paths():
        if not re.fullmatch(
            r"breadth-tasks/[a-z0-9-]+/finite-evaluation-dossier\.yaml",
            path,
        ):
            continue
        try:
            payload = yaml.safe_load(git_blob(path))
        except yaml.YAMLError:
            continue
        if not isinstance(payload, dict):
            continue
        if payload.get("generation", {}).get("mode") == (
            "mechanical_exact_gold_promotion_v1"
        ):
            generated.add(path)
    return generated


def matching_committed_identity_reports(
    task_id: str,
    report_content: bytes,
    paths: list[str],
) -> list[str]:
    """Return committed passing reports that are byte-identical to a promoted copy."""
    return [
        path
        for path, _report, _record, content in passing_records(paths).get(task_id, [])
        if content == report_content
    ]


def build_task_local_dossier(task_id: str) -> tuple[str, bytes]:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", task_id):
        raise ValueError("task_id must be a normalized benchmark identifier")
    paths = git_paths()
    tracked = set(paths)
    package = f"breadth-tasks/{task_id}"
    contract_path = f"{package}/semantic-contract.yaml"
    report_path = f"{package}/exact-source-identity.json"
    if contract_path not in tracked:
        raise ValueError(f"{task_id}: committed input is missing: {contract_path}")
    try:
        report_content = git_blob(report_path)
    except subprocess.CalledProcessError:
        destination = ROOT / report_path
        if not destination.is_file() or destination.is_symlink():
            raise ValueError(f"{task_id}: task-local identity is missing: {report_path}")
        report_content = destination.read_bytes()
        matches = matching_committed_identity_reports(task_id, report_content, paths)
        if len(matches) != 1:
            raise ValueError(
                f"{task_id}: uncommitted task-local identity must be byte-identical "
                "to one committed passing registry report"
            )
        tracked.add(report_path)
    report = mapping(json.loads(report_content), label=f"{task_id}: exact identity")
    records = report.get("tasks")
    if not isinstance(records, list) or len(records) != 1:
        raise ValueError(f"{task_id}: task-local identity must contain one task")
    record = mapping(records[0], label=f"{task_id}: exact identity task")
    if record.get("task_id") != task_id:
        raise ValueError(f"{task_id}: task-local identity names another task")
    dossier = build_dossier(
        task_id=task_id,
        contract_path=contract_path,
        report_path=report_path,
        report=report,
        record=record,
        report_content=report_content,
        tracked=tracked,
    )
    destination = f"{package}/finite-evaluation-dossier.yaml"
    return destination, yaml.safe_dump(dossier, sort_keys=False).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--task-id",
        help=(
            "build only one committed task-local exact identity dossier; "
            "do not refresh or delete any other dossier"
        ),
    )
    args = parser.parse_args()
    if args.task_id:
        path, content = build_task_local_dossier(args.task_id)
        destination = ROOT / path
        if args.check:
            if not destination.is_file() or destination.read_bytes() != content:
                raise SystemExit(f"finite evaluation dossier is stale: {path}")
            return 0
        destination.write_bytes(content)
        return 0
    outputs = rendered_outputs()
    expected_dossiers = {
        path
        for path in outputs
        if path.endswith("/finite-evaluation-dossier.yaml")
    }
    obsolete_dossiers = committed_generated_dossiers() - expected_dossiers
    if args.check:
        stale = [
            path
            for path, content in outputs.items()
            if not (ROOT / path).is_file() or (ROOT / path).read_bytes() != content
        ]
        stale.extend(sorted(obsolete_dossiers))
        if stale:
            raise SystemExit("finite evaluation dossiers are stale: " + ", ".join(stale))
        return 0
    for path in sorted(obsolete_dossiers):
        destination = ROOT / path
        if destination.is_file() and not destination.is_symlink():
            destination.unlink()
    for path, content in outputs.items():
        destination = ROOT / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
