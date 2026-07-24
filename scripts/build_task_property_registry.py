#!/usr/bin/env python3
"""Build the dataset-suitability property registry from task evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.io import load_model  # noqa: E402
from tla_agent_bench.models import (  # noqa: E402
    DatasetPropertyState,
    Gate,
    PrivateTaskSpec,
    TaskSpec,
)
from tla_agent_bench.mutations import MutantCorpus  # noqa: E402
from tla_agent_bench.task_properties import (  # noqa: E402
    EvidenceReference,
    PropertyName,
    PropertyObservation,
    PropertyStateCounts,
    TaskPropertyRecord,
    TaskPropertyRegistry,
    declared_property_map,
)
from tla_agent_bench.traces import TraceCorpus  # noqa: E402


OUTPUT = ROOT / "registry" / "task-properties.yaml"
PROMPT_READY = {"prompt_ready", "planned", "draft", "audited", "released"}
PROVISIONAL_LICENSE = "license_pending_private_calibration_only"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reference(path: Path) -> EvidenceReference:
    return EvidenceReference(
        path=path.relative_to(ROOT).as_posix(),
        sha256=_sha256(path),
    )


def _observation(
    state: DatasetPropertyState,
    reason: str,
    *paths: Path,
) -> PropertyObservation:
    return PropertyObservation(
        state=state,
        reason=reason,
        evidence=[_reference(path) for path in paths if path.is_file()],
    )


def _source_provenance(package: Path, task: TaskSpec) -> PropertyObservation:
    manifest = package / "task.yaml"
    if task.source is None:
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "source provenance is not recorded",
            manifest,
        )
    if task.source.license.identifier == PROVISIONAL_LICENSE:
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "the source license is provisional",
            manifest,
        )
    if not task.local_files:
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "source files are not imported",
            manifest,
        )
    imported: list[Path] = []
    for item in task.local_files:
        path = package / item.local_path
        if not path.is_file() or _sha256(path) != item.sha256:
            return _observation(
                DatasetPropertyState.NOT_SATISFIED,
                f"imported file differs from its manifest: {item.local_path}",
                manifest,
            )
        imported.append(path)
    return _observation(
        DatasetPropertyState.SATISFIED,
        "the pinned source, license, and imported file hashes are present",
        manifest,
        *imported,
    )


def _bounded_execution(package: Path) -> PropertyObservation:
    report = package / "source-smoke.json"
    if not report.is_file():
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "a bounded source execution is not recorded",
        )
    try:
        payload = json.loads(report.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the bounded execution report is invalid JSON",
            report,
        )
    if payload.get("diagnostic_passed") is True:
        return _observation(
            DatasetPropertyState.SATISFIED,
            "the pinned source passed its recorded bounded execution",
            report,
        )
    if payload.get("diagnostic_passed") is False:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the recorded bounded execution did not pass",
            report,
        )
    return _observation(
        DatasetPropertyState.UNKNOWN,
        "the bounded execution report has no final result",
        report,
    )


def _task_definition(package: Path, task: TaskSpec) -> PropertyObservation:
    manifest = package / "task.yaml"
    prompt = package / task.prompt_path
    interface = package / "observable-interface.yaml"
    if task.rejected:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the task is rejected",
            manifest,
            prompt,
        )
    if task.curator_status not in PROMPT_READY:
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "the task definition is not marked ready",
            manifest,
            prompt,
        )
    if not prompt.is_file():
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the ready task prompt is missing",
            manifest,
        )
    if task.observable is None and not interface.is_file():
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "the observable interface is missing",
            manifest,
            prompt,
        )
    return _observation(
        DatasetPropertyState.SATISFIED,
        "the prompt and observable interface are present",
        manifest,
        prompt,
        interface,
    )


def _identity_passed(path: Path, task_id: str) -> bool:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    if payload.get("execution", {}).get("audited_exact_config_semantics") is not True:
        return False
    matches = [
        item
        for item in payload.get("tasks", [])
        if isinstance(item, dict) and item.get("task_id") == task_id
    ]
    if len(matches) != 1:
        return False
    task = matches[0]
    directions = task.get("directions", {})
    return (
        task.get("classification") == "pass"
        and task.get("semantic_pass") is True
        and set(directions)
        == {"oracle_behavior_in_candidate", "candidate_behavior_in_oracle"}
        and all(
            isinstance(value, dict) and value.get("verdict") == "pass"
            for value in directions.values()
        )
    )


def _semantic_validation(package: Path, task_id: str) -> PropertyObservation:
    contract = package / "semantic-contract.yaml"
    config = package / "semantic-small.cfg"
    identity = package / "exact-source-identity.json"
    present = [path for path in (contract, config, identity) if path.is_file()]
    if not present:
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "semantic validation evidence is not present",
        )
    if len(present) != 3:
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "semantic validation evidence is incomplete",
            *present,
        )
    if not _identity_passed(identity, task_id):
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "exact bidirectional source identity did not pass",
            contract,
            config,
            identity,
        )
    return _observation(
        DatasetPropertyState.SATISFIED,
        "the semantic contract passed exact bidirectional source identity",
        contract,
        config,
        identity,
    )


def _evaluator_validation(package: Path, task: TaskSpec) -> PropertyObservation:
    private = package / "private"
    checks_path = private / "checks.yaml"
    if not checks_path.is_file():
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "a private evaluator manifest is not present",
        )
    evidence = [checks_path]
    try:
        checks = load_model(checks_path, PrivateTaskSpec)
    except ValueError:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the private evaluator manifest is invalid",
            checks_path,
        )
    required_gates = set(Gate) - {Gate.PACKAGE_BUILD}
    if (
        checks.task_id != task.task_id
        or not required_gates.issubset({check.gate for check in checks.checks})
    ):
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the private evaluator identity or gate coverage is incomplete",
            checks_path,
        )
    for check in checks.checks:
        for relative in (check.module, check.config):
            if relative is None:
                continue
            path = private / relative
            if not path.is_file():
                return _observation(
                    DatasetPropertyState.NOT_SATISFIED,
                    f"private evaluator file is missing: {relative}",
                    *evidence,
                )
            evidence.append(path)

    traces_path = private / "traces.yaml"
    mutants_path = private / "mutants.yaml"
    if not traces_path.is_file() or not mutants_path.is_file():
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "trace or mutant evidence is missing",
            *evidence,
        )
    evidence.extend((traces_path, mutants_path))
    try:
        traces = load_model(traces_path, TraceCorpus)
        mutants = load_model(mutants_path, MutantCorpus)
    except ValueError:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "trace or mutant evidence is invalid",
            *evidence,
        )
    positive = sum(witness.kind == "positive" for witness in traces.witnesses)
    negative = sum(witness.kind == "negative" for witness in traces.witnesses)
    complete = (
        positive == checks.positive_trace_count
        and negative == checks.negative_trace_count
        and len(mutants.mutants) >= checks.minimum_mutants
        and all(
            witness.machine_validated and witness.audit_result_digest
            for witness in traces.witnesses
        )
        and all(
            mutant.machine_distinguished and mutant.audit_result_digest
            for mutant in mutants.mutants
        )
    )
    if not complete:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "trace or mutant evidence is incomplete",
            *evidence,
        )
    if task.has_liveness:
        fairness = private / "fairness-lassos.yaml"
        if not fairness.is_file():
            return _observation(
                DatasetPropertyState.NOT_SATISFIED,
                "liveness evaluator evidence is missing",
                *evidence,
            )
        evidence.append(fairness)
    return _observation(
        DatasetPropertyState.SATISFIED,
        "the private evaluator and machine-audited evidence are complete",
        *evidence,
    )


def derive_properties(
    package: Path,
    task: TaskSpec,
) -> dict[PropertyName, PropertyObservation]:
    return {
        PropertyName.SOURCE_PROVENANCE: _source_provenance(package, task),
        PropertyName.BOUNDED_EXECUTION: _bounded_execution(package),
        PropertyName.TASK_DEFINITION: _task_definition(package, task),
        PropertyName.SEMANTIC_VALIDATION: _semantic_validation(
            package,
            task.task_id,
        ),
        PropertyName.EVALUATOR_VALIDATION: _evaluator_validation(package, task),
    }


def _task_record(manifest: Path) -> TaskPropertyRecord:
    raw = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    if "dataset_properties" not in raw:
        raise ValueError(f"{manifest.relative_to(ROOT)} lacks dataset_properties")
    task = load_model(manifest, TaskSpec)
    properties = derive_properties(manifest.parent, task)
    declared = declared_property_map(task.dataset_properties)
    observed = {name: observation.state for name, observation in properties.items()}
    if declared != observed:
        differences = ", ".join(
            (
                f"{name.value}: declared={declared[name].value}, "
                f"observed={observed[name].value}"
            )
            for name in PropertyName
            if declared[name] is not observed[name]
        )
        raise ValueError(
            f"{manifest.relative_to(ROOT)} dataset_properties differ from evidence: "
            f"{differences}"
        )
    return TaskPropertyRecord(
        task_id=task.task_id,
        manifest_path=manifest.relative_to(ROOT).as_posix(),
        manifest_sha256=_sha256(manifest),
        domain=task.domain,
        category=task.category,
        split=task.split,
        has_liveness=task.has_liveness,
        properties=properties,
    )


def build_registry(root: Path = ROOT) -> TaskPropertyRegistry:
    records = [
        _task_record(path)
        for path in sorted((root / "tasks").glob("*/task.yaml"))
    ]
    summary = {}
    for name in PropertyName:
        counts = Counter(record.properties[name].state for record in records)
        summary[name] = PropertyStateCounts(
            **{state.value: counts[state] for state in DatasetPropertyState}
        )
    return TaskPropertyRegistry(
        registry_version="task-properties-v1",
        property_names=list(PropertyName),
        summary=summary,
        tasks=records,
    )


def render_registry(registry: TaskPropertyRegistry) -> str:
    return yaml.safe_dump(
        registry.model_dump(mode="json"),
        sort_keys=False,
        allow_unicode=True,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    rendered = render_registry(build_registry())
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
        ):
            print(
                f"task property registry drift: regenerate {args.output}",
                file=sys.stderr,
            )
            return 1
        print(f"task property registry is current: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
