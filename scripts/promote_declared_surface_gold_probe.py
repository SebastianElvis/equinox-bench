#!/usr/bin/env python3
"""Promote frozen, passing declared-surface probes into semantic sidecars."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Sequence

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from build_contract_scaffolding_audit import parse_top_level_surface  # noqa: E402
from run_declared_surface_gold_probe import (  # noqa: E402
    EXPORTED_CONFIGURED_SPEC_MODE,
    NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE,
    NULLARY_OVERRIDE_RETRY_MODE,
    SANY_OPERATOR_EXPORT_MODE,
    _configured_init_next_exports,
    infer_audited_config_bindings,
    infer_audited_configured_spec_aliases,
    infer_audited_nullary_model_value_overrides,
    infer_audited_nullary_self_overrides,
    infer_exported_state_variables,
)
from tla_agent_bench.breadth_semantic import (  # noqa: E402
    ObservableSemanticContract,
    extract_constant_config,
)


MODULE_HEADER = re.compile(
    rb"(?m)^[ \t]*-{4,}[ \t]+MODULE[ \t]+"
    rb"([A-Za-z][A-Za-z0-9_]*)[ \t]+-{4,}[ \t]*\r?$"
)


@dataclass(frozen=True)
class PlannedFile:
    task_id: str
    kind: str
    path: Path
    content: bytes


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _mapping(value: Any, *, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a mapping")
    return value


def _safe_relative(value: Any, *, label: str) -> PurePosixPath:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a nonempty relative path")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or ".." in path.parts
        or "." in path.parts
        or path.as_posix() != value
    ):
        raise ValueError(f"{label} must be a normalized relative path")
    return path


def _inside(root: Path, relative: PurePosixPath, *, label: str) -> Path:
    path = root.joinpath(*relative.parts)
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{label} escapes the workspace root") from exc
    return path


def _read_regular(path: Path, *, root: Path, label: str) -> bytes:
    if path.is_symlink():
        raise ValueError(f"{label} must not be a symlink")
    resolved = path.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{label} escapes the workspace root") from exc
    if not path.is_file():
        raise ValueError(f"{label} must be a regular file")
    return path.read_bytes()


def _require_sha(content: bytes, expected: Any, *, label: str) -> None:
    if not isinstance(expected, str) or not re.fullmatch(
        r"[0-9a-f]{64}", expected
    ):
        raise ValueError(f"{label} has an invalid SHA-256")
    actual = _sha256(content)
    if actual != expected:
        raise ValueError(
            f"{label} hash drift: expected {expected}, got {actual}"
        )


def _load_report(report_path: Path, root: Path) -> tuple[dict[str, Any], bytes]:
    content = _read_regular(
        report_path,
        root=root,
        label="frozen probe report",
    )
    try:
        report = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("frozen probe report is not valid JSON") from exc
    report = _mapping(report, label="frozen probe report")
    if report.get("schema_version") != "1.0":
        raise ValueError("unsupported frozen probe schema_version")
    if report.get("diagnostic_only") is not True:
        raise ValueError("frozen probe report must be diagnostic_only=true")
    if report.get("official_pass", "missing") is not None:
        raise ValueError("frozen probe report official_pass must be null")
    if not isinstance(report.get("probe_version"), str):
        raise ValueError("frozen probe report must declare probe_version")
    if not isinstance(report.get("tasks"), list):
        raise ValueError("frozen probe report tasks must be a list")
    return report, content


def _validate_pass_evidence(record: dict[str, Any]) -> None:
    task_id = record.get("task_id", "<unknown>")
    if record.get("semantic_pass") is not True:
        raise ValueError(f"{task_id}: passing record lacks semantic_pass=true")
    if record.get("semantic_equivalence_assessed") is not True:
        raise ValueError(
            f"{task_id}: passing record lacks semantic equivalence evidence"
        )
    if record.get("official_pass", "missing") is not None:
        raise ValueError(f"{task_id}: official_pass must remain null")
    directions = _mapping(record.get("directions"), label=f"{task_id}: directions")
    expected = {"oracle_behavior_in_candidate", "candidate_behavior_in_oracle"}
    if set(directions) != expected:
        raise ValueError(f"{task_id}: bidirectional evidence is incomplete")
    for direction_name, direction_value in directions.items():
        direction = _mapping(
            direction_value,
            label=f"{task_id}: {direction_name}",
        )
        if direction.get("verdict") != "pass":
            raise ValueError(
                f"{task_id}: {direction_name} does not record verdict=pass"
            )
        for count_name in ("states_generated", "distinct_states"):
            count = direction.get(count_name)
            if not isinstance(count, int) or isinstance(count, bool) or count < 1:
                raise ValueError(
                    f"{task_id}: {direction_name} has invalid {count_name}"
                )


def _verify_manifest_metadata(
    *,
    root: Path,
    package: Path,
    record: dict[str, Any],
    source_relative: PurePosixPath,
    config_relative: PurePosixPath,
) -> None:
    task_id = record["task_id"]
    manifest_relative = _safe_relative(
        record.get("manifest_path"),
        label=f"{task_id}: manifest_path",
    )
    manifest_path = _inside(root, manifest_relative, label="manifest")
    expected_manifest = package / "breadth-task.yaml"
    if manifest_path != expected_manifest:
        raise ValueError(f"{task_id}: manifest_path does not match package_path")
    manifest_bytes = _read_regular(
        manifest_path,
        root=root,
        label=f"{task_id}: manifest",
    )
    manifest = _mapping(
        yaml.safe_load(manifest_bytes.decode("utf-8")),
        label=f"{task_id}: manifest",
    )
    if manifest.get("task_id") != task_id:
        raise ValueError(f"{task_id}: manifest task_id differs")
    source = _mapping(manifest.get("source"), label=f"{task_id}: source")
    if source.get("root") != record.get("source_path", "").removeprefix(
        f"{record['package_path']}/upstream/"
    ):
        raise ValueError(f"{task_id}: report source path differs from manifest")
    local_files = manifest.get("local_files")
    if not isinstance(local_files, list):
        raise ValueError(f"{task_id}: manifest local_files must be a list")
    root_local = source_relative.relative_to(
        _safe_relative(record["package_path"], label="package_path")
    ).as_posix()
    config_local = config_relative.as_posix()
    root_matches = [
        item
        for item in local_files
        if isinstance(item, dict)
        and item.get("role") == "root"
        and item.get("local_path") == root_local
        and item.get("sha256") == record["source_sha256"]
    ]
    config_matches = [
        item
        for item in local_files
        if isinstance(item, dict)
        and item.get("role") == "config"
        and item.get("local_path") == config_local
        and item.get("sha256") == record["config_sha256"]
        and item.get("upstream_path") == record["config_upstream_path"]
    ]
    if len(root_matches) != 1:
        raise ValueError(f"{task_id}: report root metadata differs from manifest")
    if len(config_matches) != 1:
        raise ValueError(f"{task_id}: report config metadata differs from manifest")


def _validate_record(
    record_value: Any,
    *,
    root: Path,
    exact_config_semantics: bool = False,
) -> tuple[str, Path, ObservableSemanticContract, str]:
    record = _mapping(record_value, label="probe task")
    task_id = record.get("task_id")
    if not isinstance(task_id, str) or not re.fullmatch(
        r"[a-z0-9]+(?:-[a-z0-9]+)*", task_id
    ):
        raise ValueError("probe task has invalid task_id")
    _validate_pass_evidence(record)

    package_relative = _safe_relative(
        record.get("package_path"),
        label=f"{task_id}: package_path",
    )
    if package_relative != PurePosixPath("breadth-tasks") / task_id:
        raise ValueError(f"{task_id}: package_path must be breadth-tasks/task-id")
    package = _inside(root, package_relative, label=f"{task_id}: package")
    if package.is_symlink() or not package.is_dir():
        raise ValueError(f"{task_id}: package must be a regular directory")

    source_relative = _safe_relative(
        record.get("source_path"),
        label=f"{task_id}: source_path",
    )
    if package_relative not in source_relative.parents:
        raise ValueError(f"{task_id}: source_path must be inside the package")
    source_path = _inside(root, source_relative, label=f"{task_id}: source")
    source = _read_regular(source_path, root=root, label=f"{task_id}: source")
    _require_sha(source, record.get("source_sha256"), label=f"{task_id}: source")

    module_name = record.get("module_name")
    if not isinstance(module_name, str) or not re.fullmatch(
        r"[A-Za-z][A-Za-z0-9_]*", module_name
    ):
        raise ValueError(f"{task_id}: module_name must be a TLA+ identifier")
    headers = list(MODULE_HEADER.finditer(source))
    if (
        len(headers) != 1
        or headers[0].group(1) != module_name.encode("ascii")
    ):
        raise ValueError(f"{task_id}: exact outer module header differs")
    surface = parse_top_level_surface(source)
    if not surface["supported"]:
        raise ValueError(
            f"{task_id}: audited declaration parser is unsupported: "
            + ", ".join(surface["issues"])
        )
    expected_constants = surface["constants"]
    expected_variables = surface["variables"]
    config_binding_evidence = record.get("config_binding_evidence")
    audited_config_bindings: dict[str, Any] | None = None
    audited_config_evidence: dict[str, Any] | None = None
    if config_binding_evidence is not None:
        audited_config_bindings, audited_config_evidence = (
            infer_audited_config_bindings(
                record,
                root=root,
                include_exported_operator_substitutions=(
                    "exported_operator_substitutions" in record
                ),
                configured_behavior_substitutions=record.get(
                    "configured_behavior_substitutions", {}
                ),
            )
        )
        expected_constants = audited_config_bindings.get(
            "constants", expected_constants
        )
        expected_variables = audited_config_bindings.get(
            "variables", expected_variables
        )
    operator_evidence = record.get("init_next_operator_evidence")
    if (
        isinstance(operator_evidence, dict)
        and operator_evidence.get("mode") == SANY_OPERATOR_EXPORT_MODE
    ):
        exported = infer_exported_state_variables(record, root=root)
        if operator_evidence.get("state_variables") != exported:
            raise ValueError(
                f"{task_id}: exported-state declaration evidence differs"
            )
        if (
            config_binding_evidence is not None
            and expected_variables != exported["names"]
        ):
            raise ValueError(
                f"{task_id}: config-binding and exported-state surfaces differ"
            )
        expected_variables = exported["names"]
    if (
        surface["module_name"] != module_name
        or expected_constants != record.get("constants")
        or expected_variables != record.get("variables")
    ):
        raise ValueError(
            f"{task_id}: audited module/constant/variable surface differs"
        )
    rename = _mapping(
        record.get("header_rename"),
        label=f"{task_id}: header_rename",
    )
    if (
        rename.get("from") != module_name
        or rename.get("to") != "Solution"
        or rename.get("source_sha256") != record["source_sha256"]
        or rename.get("reversible_header_only") is not True
    ):
        raise ValueError(f"{task_id}: header-only rename evidence differs")
    header = headers[0]
    candidate = (
        source[: header.start(1)] + b"Solution" + source[header.end(1) :]
    )
    restored = (
        candidate[: header.start(1)]
        + module_name.encode("ascii")
        + candidate[header.start(1) + len(b"Solution") :]
    )
    if (
        rename.get("byte_start") != header.start(1)
        or rename.get("candidate_sha256") != _sha256(candidate)
        or restored != source
    ):
        raise ValueError(f"{task_id}: header-only candidate evidence differs")

    config_local = _safe_relative(
        record.get("config_local_path"),
        label=f"{task_id}: config_local_path",
    )
    config_path = _inside(
        package,
        config_local,
        label=f"{task_id}: imported config",
    )
    config = _read_regular(
        config_path,
        root=root,
        label=f"{task_id}: imported config",
    )
    _require_sha(
        config,
        record.get("config_sha256"),
        label=f"{task_id}: imported config",
    )

    scope = _mapping(record.get("scope"), label=f"{task_id}: scope")
    constants_only = scope.get("constants_only")
    if not isinstance(constants_only, str):
        raise ValueError(f"{task_id}: scope constants_only must be a string")
    _require_sha(
        constants_only.encode("utf-8"),
        scope.get("constants_only_sha256"),
        label=f"{task_id}: constants-only scope",
    )
    if scope.get("source_config_sha256") != record["config_sha256"]:
        raise ValueError(f"{task_id}: scope config hash differs")
    if scope.get("source_config_local_path") != record["config_local_path"]:
        raise ValueError(f"{task_id}: scope config path differs")
    if scope.get("source_config_upstream_path") != record["config_upstream_path"]:
        raise ValueError(f"{task_id}: scope upstream config path differs")
    imported_constants = extract_constant_config(config.decode("utf-8"))
    if imported_constants != constants_only:
        raise ValueError(f"{task_id}: constants-only scope differs from config")

    overrides = record.get("nullary_operator_overrides", {})
    nullary_evidence = record.get("nullary_operator_override_evidence")
    if nullary_evidence is not None:
        nullary_evidence = _mapping(
            nullary_evidence,
            label=f"{task_id}: nullary_operator_override_evidence",
        )
        if (
            nullary_evidence.get("mode")
            == NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE
        ):
            expected_overrides, expected_evidence = (
                infer_audited_nullary_model_value_overrides(record, root=root)
            )
        else:
            expected_overrides, expected_evidence = (
                infer_audited_nullary_self_overrides(record, root=root)
            )
        if overrides != expected_overrides:
            raise ValueError(
                f"{task_id}: nullary operator override mapping differs from "
                "audited source/config evidence"
            )
        if nullary_evidence != expected_evidence:
            raise ValueError(
                f"{task_id}: nullary operator override evidence differs from "
                "audited source/config evidence"
            )
    elif overrides and config_binding_evidence is None:
        raise ValueError(
            f"{task_id}: nullary operator overrides lack audited evidence"
        )
    config_model_values = record.get("config_model_values", {})
    if config_binding_evidence is not None:
        assert audited_config_bindings is not None
        assert audited_config_evidence is not None
        for key, value in audited_config_bindings.items():
            if record.get(key, {}) != value:
                raise ValueError(
                    f"{task_id}: config-binding mapping differs from "
                    f"audited source/config evidence: {key}"
                )
        if config_binding_evidence != audited_config_evidence:
            raise ValueError(
                f"{task_id}: config-binding evidence differs from "
                "audited source/config evidence"
            )
    configured_spec_evidence = record.get("configured_spec_alias_evidence")
    if configured_spec_evidence is not None:
        aliases, expected_alias_evidence = infer_audited_configured_spec_aliases(
            record,
            root=root,
            include_configured_semantics=exact_config_semantics,
        )
        if (
            expected_alias_evidence["specification_definition"].get("mode")
            == EXPORTED_CONFIGURED_SPEC_MODE
        ):
            expected_state = infer_exported_state_variables(record, root=root)
            if record.get("variables") != expected_state["names"]:
                raise ValueError(
                    f"{task_id}: exported configured-spec state differs from "
                    "audited source evidence"
                )
            expected_alias_evidence = {
                **expected_alias_evidence,
                "state_variables": expected_state,
            }
        for key, value in aliases.items():
            if record.get(key) != value:
                raise ValueError(
                    f"{task_id}: configured-spec mapping differs from "
                    f"audited source/config evidence: {key}"
                )
        if record.get("candidate_init_operator_path") != aliases[
            "oracle_init_operator_path"
        ] or record.get("candidate_next_operator_path") != aliases[
            "oracle_next_operator_path"
        ]:
            raise ValueError(
                f"{task_id}: identity-probe candidate operator paths differ"
            )
        if record.get("candidate_state_constraints", []) != aliases.get(
            "oracle_state_constraints", []
        ) or record.get("candidate_action_constraints", []) != aliases.get(
            "oracle_action_constraints", []
        ):
            raise ValueError(
                f"{task_id}: identity-probe candidate constraints differ"
            )
        if configured_spec_evidence != expected_alias_evidence:
            raise ValueError(
                f"{task_id}: configured-spec evidence differs from audited "
                "source/config evidence"
            )
    elif record.get("oracle_init_operator_path") or record.get(
        "oracle_next_operator_path"
    ):
        configured = _configured_init_next_exports(record, root=root)
        if (
            not isinstance(operator_evidence, dict)
            or operator_evidence.get("mode") != SANY_OPERATOR_EXPORT_MODE
            or configured is None
        ):
            raise ValueError(
                f"{task_id}: oracle operator paths lack source-grounded evidence"
            )
        init_name, next_name, config_evidence = configured
        expected_paths = {
            "oracle_init_operator_path": [init_name],
            "oracle_next_operator_path": [next_name],
            "candidate_init_operator_path": [init_name],
            "candidate_next_operator_path": [next_name],
        }
        if any(record.get(key) != value for key, value in expected_paths.items()):
            raise ValueError(
                f"{task_id}: configured SANY operator paths differ"
            )
        if operator_evidence.get("configuration") != config_evidence:
            raise ValueError(
                f"{task_id}: configured SANY evidence differs"
            )
    contract = ObservableSemanticContract(
        oracle_module=module_name,
        candidate_module="Solution",
        constants=record.get("constants"),
        parameterized_constant_arities=record.get(
            "parameterized_constant_arities", {}
        ),
        variables=record.get("variables"),
        nullary_operator_overrides=overrides,
        module_scoped_operator_overrides=record.get(
            "module_scoped_operator_overrides", {}
        ),
        config_model_values=config_model_values,
        config_model_value_substitutions=record.get(
            "config_model_value_substitutions", {}
        ),
        config_scope_constants=record.get("config_scope_constants", []),
        config_scope_extends=record.get("config_scope_extends", []),
        config_scope_exported_operators=record.get(
            "config_scope_exported_operators", []
        ),
        config_scope_operators=record.get("config_scope_operators", {}),
        config_scope_operator_parameters=record.get(
            "config_scope_operator_parameters", {}
        ),
        config_scope_substitutions=record.get(
            "config_scope_substitutions", {}
        ),
        configured_behavior_substitutions=record.get(
            "configured_behavior_substitutions", {}
        ),
        exported_operator_substitutions=record.get(
            "exported_operator_substitutions", {}
        ),
        exported_constant_substitutions=record.get(
            "exported_constant_substitutions", {}
        ),
        init_operator="Init",
        next_operator="Next",
        oracle_init_operator_path=record.get(
            "oracle_init_operator_path", []
        ),
        oracle_next_operator_path=record.get(
            "oracle_next_operator_path", []
        ),
        oracle_state_constraints=record.get(
            "oracle_state_constraints", []
        ),
        oracle_action_constraints=record.get(
            "oracle_action_constraints", []
        ),
        allow_stuttering=True,
    )
    _verify_manifest_metadata(
        root=root,
        package=package,
        record=record,
        source_relative=source_relative,
        config_relative=config_local,
    )
    return task_id, package, contract, constants_only


def _render_contract(contract: ObservableSemanticContract) -> bytes:
    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "oracle_module": str(contract.oracle_module),
        "candidate_module": str(contract.candidate_module),
        "constants": [str(item) for item in contract.constants],
        "variables": [str(item) for item in contract.variables],
    }
    if contract.parameterized_constant_arities:
        payload["parameterized_constant_arities"] = {
            str(name): arity
            for name, arity in contract.parameterized_constant_arities.items()
        }
    if contract.nullary_operator_overrides:
        payload["nullary_operator_overrides"] = {
            str(name): str(value)
            for name, value in contract.nullary_operator_overrides.items()
        }
    if contract.module_scoped_operator_overrides:
        payload["module_scoped_operator_overrides"] = {
            str(name): value.model_dump(mode="json")
            for name, value in (
                contract.module_scoped_operator_overrides.items()
            )
        }
    if contract.config_model_values:
        payload["config_model_values"] = {
            str(name): str(value)
            for name, value in contract.config_model_values.items()
        }
    if contract.config_model_value_substitutions:
        payload["config_model_value_substitutions"] = {
            str(name): str(value)
            for name, value in (
                contract.config_model_value_substitutions.items()
            )
        }
    if contract.config_scope_constants:
        payload["config_scope_constants"] = [
            str(name) for name in contract.config_scope_constants
        ]
    if contract.config_scope_extends:
        payload["config_scope_extends"] = [
            str(name) for name in contract.config_scope_extends
        ]
    if contract.config_scope_exported_operators:
        payload["config_scope_exported_operators"] = [
            str(name) for name in contract.config_scope_exported_operators
        ]
    if contract.config_scope_operators:
        payload["config_scope_operators"] = {
            str(name): expression
            for name, expression in contract.config_scope_operators.items()
        }
    if contract.config_scope_operator_parameters:
        payload["config_scope_operator_parameters"] = {
            str(name): [str(parameter) for parameter in parameters]
            for name, parameters in (
                contract.config_scope_operator_parameters.items()
            )
        }
    if contract.config_scope_substitutions:
        payload["config_scope_substitutions"] = {
            str(name): str(target)
            for name, target in contract.config_scope_substitutions.items()
        }
    if contract.configured_behavior_substitutions:
        payload["configured_behavior_substitutions"] = {
            str(name): str(target)
            for name, target in (
                contract.configured_behavior_substitutions.items()
            )
        }
    if contract.exported_operator_substitutions:
        payload["exported_operator_substitutions"] = {
            str(name): str(target)
            for name, target in contract.exported_operator_substitutions.items()
        }
    if contract.exported_constant_substitutions:
        payload["exported_constant_substitutions"] = {
            str(name): str(target)
            for name, target in contract.exported_constant_substitutions.items()
        }
    payload.update(
        {
            "init_operator": str(contract.init_operator),
            "next_operator": str(contract.next_operator),
            "allow_stuttering": contract.allow_stuttering,
        }
    )
    if contract.oracle_init_operator_path:
        payload["oracle_init_operator_path"] = [
            str(item) for item in contract.oracle_init_operator_path
        ]
    if contract.oracle_next_operator_path:
        payload["oracle_next_operator_path"] = [
            str(item) for item in contract.oracle_next_operator_path
        ]
    if contract.oracle_state_constraints:
        payload["oracle_state_constraints"] = [
            str(item) for item in contract.oracle_state_constraints
        ]
    if contract.oracle_action_constraints:
        payload["oracle_action_constraints"] = [
            str(item) for item in contract.oracle_action_constraints
        ]
    return yaml.safe_dump(payload, sort_keys=False).encode("utf-8")


def _render_calibration_stub(
    *,
    report: dict[str, Any],
    report_relative: PurePosixPath,
    report_sha256: str,
    record: dict[str, Any],
) -> bytes:
    task_id = record["task_id"]
    lines = [
        f"# {task_id} bounded semantic promotion",
        "",
        f"Generated from frozen probe `{report_relative.as_posix()}` at SHA-256",
        f"`{report_sha256}`.",
        "",
        "## Evidence",
        "",
        f"- Probe version: `{report['probe_version']}`",
        f"- Classification: `{record['classification']}`",
        f"- Oracle module: `{record['module_name']}`",
        f"- Source SHA-256: `{record['source_sha256']}`",
        f"- Config SHA-256: `{record['config_sha256']}`",
        "- Semantic equivalence assessed: `true`",
        "- Semantic pass: `true`",
        "- Official pass: `null`",
        "",
        "| Direction | Generated | Distinct | Depth | TLC seconds |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in (
        "oracle_behavior_in_candidate",
        "candidate_behavior_in_oracle",
    ):
        direction = record["directions"][name]
        lines.append(
            f"| `{name}` | {direction['states_generated']} | "
            f"{direction['distinct_states']} | {direction.get('depth', '—')} | "
            f"{direction.get('duration_seconds', '—')} |"
        )
    lines.extend(
        [
            "",
            "## Limitations",
            "",
            "- This is a finite, header-only identity control.",
            "- It does not establish unbounded equivalence or agent performance.",
            "- It does not create an official benchmark verdict.",
            "",
        ]
    )
    return "\n".join(lines).encode("utf-8")


def plan_promotions(
    report_path: Path,
    *,
    root: Path = REPO_ROOT,
    calibration_stubs: bool = False,
) -> tuple[list[PlannedFile], dict[str, Any]]:
    root = root.resolve()
    report_path = report_path if report_path.is_absolute() else root / report_path
    report_path = report_path.resolve()
    report, report_content = _load_report(report_path, root)
    report_relative = PurePosixPath(report_path.relative_to(root).as_posix())
    execution = report.get("execution", {})
    if not isinstance(execution, dict):
        raise ValueError("frozen probe report execution must be a mapping")
    retry_enabled = execution.get(
        "audited_nullary_self_override_retry", False
    )
    model_value_retry_enabled = execution.get(
        "audited_nullary_model_value_override_retry", False
    )
    config_retry_enabled = execution.get(
        "audited_config_binding_retry", False
    )
    exact_config_semantics = execution.get(
        "audited_exact_config_semantics", False
    )
    if exact_config_semantics not in {True, False}:
        raise ValueError("exact config semantics flag must be boolean")
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for value in report["tasks"]:
        record = _mapping(value, label="probe task")
        task_id = record.get("task_id")
        if not isinstance(task_id, str):
            raise ValueError("probe task must declare task_id")
        if task_id in seen:
            raise ValueError(f"duplicate probe task_id: {task_id}")
        seen.add(task_id)
        if record.get("classification") == "pass":
            if (
                record.get("nullary_operator_overrides")
                and retry_enabled is not True
                and model_value_retry_enabled is not True
                and config_retry_enabled is not True
            ):
                raise ValueError(
                    f"{task_id}: nullary operator overrides require an "
                    "explicit audited retry report"
                )
            nullary_evidence = record.get("nullary_operator_override_evidence")
            if retry_enabled is True and (
                not isinstance(nullary_evidence, dict)
                or nullary_evidence.get("mode") != NULLARY_OVERRIDE_RETRY_MODE
            ):
                raise ValueError(
                    f"{task_id}: self-override retry evidence mode differs"
                )
            if model_value_retry_enabled is True and (
                not isinstance(nullary_evidence, dict)
                or nullary_evidence.get("mode")
                != NULLARY_MODEL_VALUE_OVERRIDE_RETRY_MODE
            ):
                raise ValueError(
                    f"{task_id}: model-value override retry evidence mode differs"
                )
            if (
                record.get("config_binding_evidence")
                and config_retry_enabled is not True
            ):
                raise ValueError(
                    f"{task_id}: config bindings require an explicit "
                    "audited retry report"
                )
            records.append(record)

    planned: list[PlannedFile] = []
    promoted_ids: list[str] = []
    for record in records:
        task_id, package, contract, constants_only = _validate_record(
            record,
            root=root,
            exact_config_semantics=exact_config_semantics,
        )
        promoted_ids.append(task_id)
        planned.extend(
            [
                PlannedFile(
                    task_id,
                    "semantic_contract",
                    package / "semantic-contract.yaml",
                    _render_contract(contract),
                ),
                PlannedFile(
                    task_id,
                    "semantic_small_config",
                    package / "semantic-small.cfg",
                    (
                        constants_only + ("\n" if constants_only else "")
                    ).encode("utf-8"),
                ),
            ]
        )
        if calibration_stubs:
            planned.append(
                PlannedFile(
                    task_id,
                    "calibration_stub",
                    root
                    / "docs"
                    / "archive"
                    / "calibration"
                    / f"{task_id}-bounded-semantic-gold.md",
                    _render_calibration_stub(
                        report=report,
                        report_relative=report_relative,
                        report_sha256=_sha256(report_content),
                        record=record,
                    ),
                )
            )

    destinations = [item.path for item in planned]
    if len(destinations) != len(set(destinations)):
        raise ValueError("promotion plan contains duplicate destination paths")
    for destination in destinations:
        try:
            destination.parent.resolve().relative_to(root)
        except ValueError as exc:
            raise ValueError("promotion destination escapes workspace root") from exc
    existing = sorted(
        path for path in destinations if path.exists() or path.is_symlink()
    )
    if existing:
        rendered = ", ".join(path.relative_to(root).as_posix() for path in existing)
        raise FileExistsError(f"promotion destinations already exist: {rendered}")
    summary = {
        "schema_version": "1.0",
        "kind": "declared_surface_gold_probe_promotion",
        "report_path": report_relative.as_posix(),
        "report_sha256": _sha256(report_content),
        "probe_version": report["probe_version"],
        "passing_records": len(records),
        "promoted_task_ids": promoted_ids,
        "planned_files": [
            {
                "task_id": item.task_id,
                "kind": item.kind,
                "path": item.path.relative_to(root).as_posix(),
                "sha256": _sha256(item.content),
            }
            for item in planned
        ],
        "official_pass": None,
    }
    return planned, summary


def execute_promotions(planned: Sequence[PlannedFile]) -> None:
    for item in planned:
        item.path.parent.mkdir(parents=True, exist_ok=True)
    for item in planned:
        with item.path.open("xb") as stream:
            stream.write(item.content)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--calibration-stubs", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    planned, summary = plan_promotions(
        args.report,
        root=args.root,
        calibration_stubs=args.calibration_stubs,
    )
    if not args.dry_run:
        execute_promotions(planned)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
