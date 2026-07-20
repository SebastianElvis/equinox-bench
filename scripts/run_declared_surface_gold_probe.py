#!/usr/bin/env python3
"""Probe exact imported TLA+ roots with temporary identity contracts.

This is deliberately a diagnostic batch tool. It never writes task contracts
or protocol logic, and it never turns a semantic result into an official task
verdict.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path
from typing import Any, Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "registry" / "contract-scaffolding-audit.yaml"
DEFAULT_OUTPUT = (
    ROOT
    / "registry"
    / "declared-surface-gold-probe-smallest10.json"
)
CLASSIFICATION = "high_confidence_declared_surface"
PROBE_COUNT = 10
TIMEOUT_SECONDS = 60
MODULE_HEADER = re.compile(
    rb"(?m)^(\s*-{4,}\s*MODULE\s+)([A-Za-z][A-Za-z0-9_]*)(\s*-{4,}\s*)$"
)
OPERATOR = re.compile(
    rb"(?m)^[ \t]*(Init|Next)[ \t]*(?:\\([^\\r\\n]*\\))?[ \t]*=="
)


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected YAML mapping in {path}")
    return payload


def imported_configs(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for item in manifest.get("local_files", [])
        if item.get("role") == "config"
    ]


def verified_header_rename(
    source: bytes, expected_module: str
) -> tuple[bytes, dict[str, Any]]:
    matches = list(MODULE_HEADER.finditer(source))
    matching = [
        match
        for match in matches
        if match.group(2).decode("ascii") == expected_module
    ]
    if len(matches) != 1 or len(matching) != 1:
        raise ValueError(
            f"expected exactly one outer header for {expected_module}, "
            f"found {len(matches)} headers and {len(matching)} matches"
        )
    match = matching[0]
    candidate = source[: match.start(2)] + b"Solution" + source[match.end(2) :]
    restored = (
        candidate[: match.start(2)]
        + expected_module.encode("ascii")
        + candidate[match.start(2) + len(b"Solution") :]
    )
    if restored != source:
        raise ValueError("candidate is not a reversible module-header-only rename")
    return candidate, {
        "from": expected_module,
        "to": "Solution",
        "byte_start": match.start(2),
        "source_sha256": sha256(source),
        "candidate_sha256": sha256(candidate),
        "reversible_header_only": True,
    }


def has_init_next(source: bytes) -> bool:
    found = {match.group(1).decode("ascii") for match in OPERATOR.finditer(source)}
    return found == {"Init", "Next"}


def select_probes(
    *,
    root: Path = ROOT,
    audit_path: Path = AUDIT,
    count: int = PROBE_COUNT,
    exclude_task_ids: set[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the smallest eligible roots and explicit excluded records."""

    audit = load_yaml(audit_path)
    excluded_ids = exclude_task_ids or set()
    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for record in audit["tasks"]:
        if record["classification"] != CLASSIFICATION:
            continue
        if record["semantic_contract_evidence"]["present"]:
            continue
        task_id = record["task_id"]
        source_path = root / record["root"]["local_path"]
        manifest_path = root / record["manifest_path"]
        package_path = manifest_path.parent
        source = source_path.read_bytes()
        reason: str | None = None
        if task_id in excluded_ids:
            reason = "excluded_by_report"
        elif (package_path / "semantic-contract.yaml").exists():
            reason = "working_tree_semantic_contract_present"
        elif sha256(source) != record["root"]["sha256"]:
            reason = "source_hash_mismatch"
        elif not has_init_next(source):
            reason = "init_next_not_verified"
        else:
            try:
                verified_header_rename(source, record["root"]["module_name"])
            except ValueError:
                reason = "header_rename_not_verified"
        manifest = load_yaml(manifest_path)
        configs = imported_configs(manifest)
        if reason is None and not configs:
            reason = "no_imported_config"
        if reason is not None:
            excluded.append(
                {
                    "task_id": task_id,
                    "source_bytes": len(source),
                    "reason": reason,
                }
            )
            continue
        config = configs[0]
        eligible.append(
            {
                "task_id": task_id,
                "domain": record["domain"],
                "manifest_path": record["manifest_path"],
                "package_path": str(Path(record["manifest_path"]).parent),
                "source_path": record["root"]["local_path"],
                "source_bytes": len(source),
                "source_sha256": record["root"]["sha256"],
                "module_name": record["root"]["module_name"],
                "constants": record["declared_surface"]["constants"],
                "variables": record["declared_surface"]["variables"],
                "config_local_path": config["local_path"],
                "config_upstream_path": config["upstream_path"],
                "config_sha256": config["sha256"],
            }
        )
    eligible.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    excluded.sort(key=lambda item: (item["source_bytes"], item["task_id"]))
    return eligible[:count], excluded


def constants_only(config_text: str) -> str:
    # Keep this import local so selection and report checks do not depend on
    # evaluator dependencies beyond the repository's normal environment.
    import sys

    sys.path.insert(0, str(ROOT / "src"))
    from tla_agent_bench.breadth_semantic import extract_constant_config

    return extract_constant_config(config_text)


def semantic_contract(probe: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "oracle_module": probe["module_name"],
        "candidate_module": "Solution",
        "constants": probe["constants"],
        "variables": probe["variables"],
        "init_operator": "Init",
        "next_operator": "Next",
        "allow_stuttering": True,
    }


def classify_result(
    *, returncode: int, payload: dict[str, Any] | None, stderr: str
) -> tuple[str, str | None]:
    if payload is None:
        return "infrastructure_error", stderr[-2000:] or "no JSON result"
    if payload.get("official_pass", "missing") is not None:
        return "infrastructure_error", "evaluator did not preserve official_pass=null"
    gates = payload.get("gates", {})
    verdicts = [
        (gate.get("tlc") or {}).get("verdict")
        for gate in gates.values()
        if isinstance(gate, dict)
    ]
    timed_out = any(
        (gate.get("sany") or {}).get("timed_out")
        or (gate.get("tlc") or {}).get("timed_out")
        for gate in gates.values()
        if isinstance(gate, dict)
    )
    if "timeout" in verdicts or timed_out:
        return "timeout", None
    if returncode == 0 and payload.get("semantic_pass") is True:
        return "pass", None
    return "infrastructure_error", (
        "exact identity probe did not pass: " + ", ".join(map(str, verdicts))
    )


def run_one(
    probe: dict[str, Any],
    *,
    image: str,
    timeout_seconds: int,
    root: Path = ROOT,
) -> dict[str, Any]:
    package = root / probe["package_path"]
    source = (root / probe["source_path"]).read_bytes()
    candidate, rename = verified_header_rename(source, probe["module_name"])
    config_path = package / probe["config_local_path"]
    config_bytes = config_path.read_bytes()
    if sha256(config_bytes) != probe["config_sha256"]:
        raise ValueError(f"config hash mismatch for {probe['task_id']}")
    finite_config = constants_only(config_bytes.decode("utf-8"))

    with tempfile.TemporaryDirectory(prefix="gold-probe-task-") as task_tmp_name:
        with tempfile.TemporaryDirectory(
            prefix="gold-probe-candidate-"
        ) as candidate_tmp_name:
            task_tmp = Path(task_tmp_name)
            candidate_tmp = Path(candidate_tmp_name)
            shutil.copytree(package, task_tmp, dirs_exist_ok=True)
            contract_path = task_tmp / "__gold_probe_contract.yaml"
            finite_path = task_tmp / "__gold_probe_constants.cfg"
            contract_path.write_text(
                yaml.safe_dump(semantic_contract(probe), sort_keys=False),
                encoding="utf-8",
            )
            finite_path.write_text(
                finite_config + ("\n" if finite_config else ""),
                encoding="utf-8",
            )
            (candidate_tmp / "Solution.tla").write_bytes(candidate)
            command = [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--cpus",
                "8",
                "--memory",
                "16g",
                "-v",
                f"{task_tmp}:/task:ro",
                "-v",
                f"{candidate_tmp}:/candidate:ro",
                image,
                "evaluate-breadth-semantics",
                "/task/breadth-task.yaml",
                "/candidate",
                "/task/__gold_probe_contract.yaml",
                "/task/__gold_probe_constants.cfg",
                "--root",
                "/task",
                "--timeout-seconds",
                str(timeout_seconds),
            ]
            try:
                process = subprocess.run(
                    command,
                    cwd=root,
                    text=True,
                    capture_output=True,
                    timeout=2 * timeout_seconds + 30,
                    check=False,
                )
                try:
                    payload = json.loads(process.stdout)
                except json.JSONDecodeError:
                    payload = None
                classification, error = classify_result(
                    returncode=process.returncode,
                    payload=payload,
                    stderr=process.stderr,
                )
            except subprocess.TimeoutExpired as exc:
                process = None
                payload = None
                classification = "timeout"
                error = f"outer process exceeded {2 * timeout_seconds + 30}s"

    directions: dict[str, Any] = {}
    if payload is not None:
        for name, gate in payload.get("gates", {}).items():
            tlc = gate.get("tlc") or {}
            direction = {
                "verdict": tlc.get("verdict"),
                "states_generated": tlc.get("states_found"),
                "distinct_states": tlc.get("distinct_states"),
                "duration_seconds": tlc.get("duration_seconds"),
                "depth": _parse_depth(tlc.get("stdout_tail", "")),
            }
            if tlc.get("verdict") != "pass":
                sany = gate.get("sany") or {}
                direction["diagnostic"] = {
                    "sany_exit_code": sany.get("exit_code"),
                    "sany_stderr_tail": sany.get("stderr_tail", "")[-2000:],
                    "sany_stdout_tail": sany.get("stdout_tail", "")[-2000:],
                    "tlc_exit_code": tlc.get("exit_code"),
                    "tlc_stderr_tail": tlc.get("stderr_tail", "")[-2000:],
                    "tlc_stdout_tail": tlc.get("stdout_tail", "")[-2000:],
                }
            directions[name] = direction
    return {
        **probe,
        "selection_rank": None,
        "classification": classification,
        "error": error,
        "header_rename": rename,
        "scope": {
            "source_config_local_path": probe["config_local_path"],
            "source_config_upstream_path": probe["config_upstream_path"],
            "source_config_sha256": probe["config_sha256"],
            "constants_only": finite_config,
            "constants_only_sha256": sha256(finite_config.encode("utf-8")),
        },
        "directions": directions,
        "semantic_pass": payload.get("semantic_pass") if payload else None,
        "semantic_equivalence_assessed": (
            payload.get("semantic_equivalence_assessed") if payload else None
        ),
        "official_pass": None,
        "toolchain": payload.get("toolchain") if payload else None,
        "docker_returncode": process.returncode if process is not None else None,
    }


def _parse_depth(output: str) -> int | None:
    match = re.search(r"depth of the complete state graph search is (\d+)", output)
    return int(match.group(1)) if match else None


def report_task_ids(path: Path) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [task["task_id"] for task in payload["tasks"]]


def _exclude_report_metadata(
    paths: Sequence[Path],
    *,
    root: Path = ROOT,
) -> tuple[list[dict[str, str]], set[str]]:
    """Return ordered path/hash evidence and the deterministic task-ID union."""

    metadata: list[dict[str, str]] = []
    excluded_ids: set[str] = set()
    resolved_paths: set[Path] = set()
    for raw_path in paths:
        path = raw_path if raw_path.is_absolute() else root / raw_path
        if path.is_symlink():
            raise ValueError(f"exclude report must not be a symlink: {raw_path}")
        path = path.resolve()
        try:
            relative = path.relative_to(root)
        except ValueError as exc:
            raise ValueError(
                f"exclude report must be inside the repository: {raw_path}"
            ) from exc
        if path in resolved_paths:
            raise ValueError(f"duplicate exclude report: {relative.as_posix()}")
        resolved_paths.add(path)
        if not path.is_file():
            raise ValueError(
                f"exclude report must be a regular file: {relative.as_posix()}"
            )
        content = path.read_bytes()
        payload = json.loads(content)
        tasks = payload.get("tasks") if isinstance(payload, dict) else None
        if not isinstance(tasks, list):
            raise ValueError(
                f"exclude report tasks must be a list: {relative.as_posix()}"
            )
        task_ids = [
            task.get("task_id") if isinstance(task, dict) else None
            for task in tasks
        ]
        if (
            any(not isinstance(task_id, str) for task_id in task_ids)
            or len(task_ids) != len(set(task_ids))
        ):
            raise ValueError(
                f"exclude report task IDs must be unique strings: "
                f"{relative.as_posix()}"
            )
        excluded_ids.update(task_ids)
        metadata.append(
            {
                "path": relative.as_posix(),
                "sha256": sha256(content),
            }
        )
    return metadata, excluded_ids


def _validate_selection_exclusions(
    selection: dict[str, Any],
    *,
    root: Path = ROOT,
) -> None:
    """Validate legacy or multi-report exclusion evidence against exact files."""

    legacy_path = selection.get("exclude_report")
    legacy_hash = selection.get("exclude_report_sha256")
    multi_present = "exclude_reports" in selection
    frozen_input = selection.get("frozen_input")
    if frozen_input is not None and (legacy_path is not None or multi_present):
        raise ValueError("exclude reports and frozen input are mutually exclusive")

    if multi_present:
        if legacy_path is not None or legacy_hash is not None:
            raise ValueError(
                "multi-report selection must not also declare legacy exclusion"
            )
        raw_metadata = selection["exclude_reports"]
        if not isinstance(raw_metadata, list) or not raw_metadata:
            raise ValueError("exclude_reports must be a nonempty ordered list")
        paths: list[Path] = []
        expected_metadata: list[dict[str, str]] = []
        for item in raw_metadata:
            if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
                raise ValueError(
                    "each exclude_reports item must contain path and sha256"
                )
            if not isinstance(item["path"], str) or not isinstance(
                item["sha256"], str
            ):
                raise ValueError("exclude_reports path/hash must be strings")
            paths.append(Path(item["path"]))
            expected_metadata.append(item)
        actual_metadata, excluded_ids = _exclude_report_metadata(
            paths,
            root=root,
        )
        if actual_metadata != expected_metadata:
            raise ValueError("exclude_reports path/hash metadata drift")
    elif legacy_path is not None or legacy_hash is not None:
        if not isinstance(legacy_path, str) or not isinstance(legacy_hash, str):
            raise ValueError(
                "legacy exclude_report path/hash must both be strings"
            )
        actual_metadata, excluded_ids = _exclude_report_metadata(
            [Path(legacy_path)],
            root=root,
        )
        if actual_metadata[0] != {
            "path": legacy_path,
            "sha256": legacy_hash,
        }:
            raise ValueError("legacy exclude_report path/hash metadata drift")
    else:
        excluded_ids = set()

    recorded_ids = selection.get("excluded_task_ids")
    if recorded_ids is not None and recorded_ids != sorted(excluded_ids):
        raise ValueError("excluded_task_ids differ from exclusion report union")


def frozen_probe_inputs(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    keys = {
        "task_id",
        "domain",
        "manifest_path",
        "package_path",
        "source_path",
        "source_bytes",
        "source_sha256",
        "module_name",
        "constants",
        "variables",
        "config_local_path",
        "config_upstream_path",
        "config_sha256",
    }
    return [{key: task[key] for key in keys} for task in payload["tasks"]]


def build_report(
    *,
    image: str,
    timeout_seconds: int,
    exclude_report: Path | None = None,
    exclude_reports: Sequence[Path] | None = None,
    frozen_input: Path | None = None,
    probe_version: str = "declared-surface-smallest10-v1",
) -> dict[str, Any]:
    if exclude_report is not None and exclude_reports is not None:
        raise ValueError(
            "exclude_report and exclude_reports cannot be used together"
        )
    if exclude_reports is not None and not exclude_reports:
        raise ValueError("exclude_reports must not be empty")
    requested_exclusions = (
        list(exclude_reports)
        if exclude_reports is not None
        else ([exclude_report] if exclude_report is not None else [])
    )
    if requested_exclusions and frozen_input is not None:
        raise ValueError("--exclude-report and --frozen-input are mutually exclusive")
    exclusion_metadata, exclude_ids = _exclude_report_metadata(
        requested_exclusions,
        root=ROOT,
    )
    if frozen_input is not None:
        probes = frozen_probe_inputs(frozen_input)
        excluded: list[dict[str, Any]] = []
    else:
        probes, excluded = select_probes(exclude_task_ids=exclude_ids)
    results = []
    for rank, probe in enumerate(probes, start=1):
        result = run_one(
            probe,
            image=image,
            timeout_seconds=timeout_seconds,
        )
        result["selection_rank"] = rank
        results.append(result)
    counts: dict[str, int] = {}
    for result in results:
        key = result["classification"]
        counts[key] = counts.get(key, 0) + 1
    selection: dict[str, Any] = {
        "audit_path": AUDIT.relative_to(ROOT).as_posix(),
        "audit_sha256": sha256(AUDIT.read_bytes()),
        "classification": CLASSIFICATION,
        "requires_semantic_contract_absent": True,
        "order": ["source_bytes", "task_id"],
        "count": PROBE_COUNT,
        "requires_verified_init_next": True,
        "requires_verified_header_only_rename": True,
        "requires_imported_config": True,
        "exclude_report": (
            exclusion_metadata[0]["path"]
            if exclude_report is not None
            else None
        ),
        "exclude_report_sha256": (
            exclusion_metadata[0]["sha256"]
            if exclude_report is not None
            else None
        ),
        "excluded_task_ids": sorted(exclude_ids),
        "frozen_input": (
            frozen_input.relative_to(ROOT).as_posix()
            if frozen_input is not None
            else None
        ),
        "frozen_input_sha256": (
            sha256(frozen_input.read_bytes())
            if frozen_input is not None
            else None
        ),
    }
    if exclude_reports is not None:
        selection["exclude_reports"] = exclusion_metadata
    return {
        "schema_version": "1.0",
        "probe_version": probe_version,
        "generated_at": date.today().isoformat(),
        "diagnostic_only": True,
        "official_pass": None,
        "selection": selection,
        "execution": {
            "sequential": True,
            "network": "none",
            "docker_image": image,
            "timeout_seconds_per_direction": timeout_seconds,
        },
        "summary": {"tasks": len(results), "by_classification": counts},
        "eligible_exclusions_before_cutoff": [
            item
            for item in excluded
            if item["source_bytes"]
            <= max(result["source_bytes"] for result in results)
        ],
        "tasks": results,
    }


def validate_report(report: dict[str, Any]) -> None:
    tasks = report["tasks"]
    actual_ids = [task["task_id"] for task in tasks]
    if len(tasks) != PROBE_COUNT or len(actual_ids) != len(set(actual_ids)):
        raise ValueError("frozen report must contain ten unique tasks")
    ordering = [(task["source_bytes"], task["task_id"]) for task in tasks]
    if ordering != sorted(ordering):
        raise ValueError("frozen report tasks are not in declared selection order")
    if report.get("official_pass", "missing") is not None:
        raise ValueError("report must preserve official_pass=null")
    if report["execution"]["timeout_seconds_per_direction"] > TIMEOUT_SECONDS:
        raise ValueError("probe timeout exceeds 60 seconds per direction")
    _validate_selection_exclusions(report["selection"], root=ROOT)
    for task in report["tasks"]:
        if task.get("official_pass", "missing") is not None:
            raise ValueError(f"{task['task_id']} official_pass must be null")
        if task["source_sha256"] != sha256(
            (ROOT / task["source_path"]).read_bytes()
        ):
            raise ValueError(f"{task['task_id']} source drift")
        if not task["header_rename"]["reversible_header_only"]:
            raise ValueError(f"{task['task_id']} rename was not verified")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--image", default="tla-agent-bench:semantic-current")
    parser.add_argument("--timeout-seconds", type=int, default=TIMEOUT_SECONDS)
    parser.add_argument("--exclude-report", type=Path, action="append")
    parser.add_argument("--frozen-input", type=Path)
    parser.add_argument(
        "--probe-version", default="declared-surface-smallest10-v1"
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.timeout_seconds < 1 or args.timeout_seconds > TIMEOUT_SECONDS:
        parser.error("--timeout-seconds must be between 1 and 60")
    for attribute in ("output", "frozen_input"):
        value = getattr(args, attribute)
        if value is not None and not value.is_absolute():
            setattr(args, attribute, (ROOT / value).resolve())
    if args.exclude_report is not None:
        args.exclude_report = [
            value.resolve() if value.is_absolute() else (ROOT / value).resolve()
            for value in args.exclude_report
        ]
    if args.exclude_report and args.frozen_input is not None:
        parser.error("--exclude-report and --frozen-input are mutually exclusive")
    if args.check:
        validate_report(json.loads(args.output.read_text(encoding="utf-8")))
        return 0
    legacy_exclude = (
        args.exclude_report[0]
        if args.exclude_report is not None and len(args.exclude_report) == 1
        else None
    )
    multi_excludes = (
        args.exclude_report
        if args.exclude_report is not None and len(args.exclude_report) > 1
        else None
    )
    report = build_report(
        image=args.image,
        timeout_seconds=args.timeout_seconds,
        exclude_report=legacy_exclude,
        exclude_reports=multi_excludes,
        frozen_input=args.frozen_input,
        probe_version=args.probe_version,
    )
    validate_report(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
