#!/usr/bin/env python3
"""Build dataset metadata from task records."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.intake import PROMPT_READY_STATUSES  # noqa: E402
from tla_agent_bench.io import load_model, sha256_file  # noqa: E402
from tla_agent_bench.models import DatasetPropertyState, TaskSpec  # noqa: E402
from tla_agent_bench.tla.modules import stage1_input_digests  # noqa: E402
from tla_agent_bench.task_package import (  # noqa: E402
    BOUNDED_BEHAVIOR_COMPARISON,
    BOUNDED_EXECUTION,
    TASK_INTERFACE,
    TASK_MANIFEST,
    package_root_from_manifest,
    task_manifests,
)
from tla_dataset_curator.behavior_suitability import (  # noqa: E402
    BoundedBehaviorComparisonRecord,
    record_is_current,
)
from tla_dataset_curator.task_definition import (  # noqa: E402
    TASK_DEFINITION_REVIEW,
    TaskDefinitionReview,
    task_definition_review_is_current,
)
from tla_agent_bench.dataset import (  # noqa: E402
    DatasetMetadata,
    FileRecord,
    PropertyName,
    PropertyObservation,
    PropertyStateCounts,
    TaskPropertyRecord,
    declared_property_map,
)


OUTPUT = ROOT / "dataset" / "metadata.yaml"
PROVISIONAL_LICENSE = "license_pending_private_only"


def _file_record(path: Path) -> FileRecord:
    return FileRecord(
        path=path.relative_to(ROOT).as_posix(),
        sha256=sha256_file(path),
    )


def _observation(
    state: DatasetPropertyState,
    reason: str,
    *paths: Path,
) -> PropertyObservation:
    return PropertyObservation(
        state=state,
        reason=reason,
        records=[_file_record(path) for path in paths if path.is_file()],
    )


def _source_record(package: Path, task: TaskSpec) -> PropertyObservation:
    manifest = package / TASK_MANIFEST
    if task.source_record.license.identifier == PROVISIONAL_LICENSE:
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
        if not path.is_file() or sha256_file(path) != item.sha256:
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


def _bounded_execution(package: Path, task: TaskSpec) -> PropertyObservation:
    report = package / BOUNDED_EXECUTION
    if not report.is_file():
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "a bounded source execution is not recorded",
        )
    try:
        payload = yaml.safe_load(report.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the bounded execution report is invalid YAML",
            report,
        )
    # A record describes one exact package state. A later change to the source
    # record or to the observable interface makes it stale, so the property
    # returns to `unknown` until a curator runs the execution again.
    if payload.get("inputs") != stage1_input_digests(task, package):
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "the bounded execution record does not match the current package records",
            report,
        )
    if payload.get("execution_attempted") is not True:
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the pinned source executed no finite configuration",
            report,
        )
    # The reachability check reads the observable interface. Without that file
    # the run measured no declared action, so the record shows a bounded
    # execution that no interface constrains. That is an unmeasured task, not a
    # refuted one, and it must not pass on the strength of the checks that ran.
    reachability = payload.get("required_action_reachability")
    if (
        isinstance(reachability, dict)
        and reachability.get("reason") == "observable_interface_missing"
    ):
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "the observable interface is missing, so the bounded execution "
            "reached no declared action",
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


def _bounded_behavior_comparison(
    package: Path,
    task: TaskSpec,
) -> PropertyObservation:
    report = package / BOUNDED_BEHAVIOR_COMPARISON
    if not report.is_file():
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "a bounded behavior comparison is not recorded",
        )
    try:
        payload = yaml.safe_load(report.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(
            f"the bounded behavior comparison report is invalid YAML: {report}"
        ) from exc
    if not isinstance(payload, dict):
        raise ValueError(
            f"the bounded behavior comparison report is not a mapping: {report}"
        )
    if payload.get("schema_version") != "3.0":
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "the bounded behavior comparison uses a legacy evidence schema",
            report,
        )
    record = BoundedBehaviorComparisonRecord.model_validate(payload)
    try:
        current = record_is_current(record, package, task, repository=ROOT)
    except (OSError, ValueError):
        current = False
    if not current:
        return _observation(
            DatasetPropertyState.UNKNOWN,
            "the bounded behavior comparison record is stale",
            report,
        )
    setup_verdicts = (
        record.checks.package_build,
        record.checks.execution,
        record.checks.multiple_state,
    )
    behavior_verdicts = (
        record.checks.required_behavior,
        record.checks.extra_behavior,
    )
    if setup_verdicts == ("pass", "pass", "pass") and behavior_verdicts == (
        "pass",
        "pass",
    ):
        return _observation(
            DatasetPropertyState.SATISFIED,
            "the source-derived control passed both behavior directions",
            report,
        )
    if setup_verdicts == ("pass", "pass", "pass") and (
        "resource_limit" in behavior_verdicts
    ):
        return _observation(
            DatasetPropertyState.NOT_SATISFIED,
            "the source-derived control reached a scored resource limit",
            report,
        )
    return _observation(
        DatasetPropertyState.UNKNOWN,
        "the source-derived control did not pass all prerequisite gates or "
        "found a mismatch or infrastructure error",
        report,
    )


def _task_definition(package: Path, task: TaskSpec) -> PropertyObservation:
    manifest = package / TASK_MANIFEST
    prompt = package / task.prompt_path
    interface = package / TASK_INTERFACE
    review_path = package / TASK_DEFINITION_REVIEW
    if task.curator_status not in PROMPT_READY_STATUSES:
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
    if review_path.is_file():
        try:
            payload = yaml.safe_load(review_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ValueError(
                f"the task definition review is invalid YAML: {review_path}"
            ) from exc
        if not isinstance(payload, dict):
            raise ValueError(
                f"the task definition review is not a mapping: {review_path}"
            )
        review = TaskDefinitionReview.model_validate(payload)
        try:
            current = task_definition_review_is_current(review, package, task)
        except (OSError, ValueError):
            current = False
        if not current:
            return _observation(
                DatasetPropertyState.UNKNOWN,
                "the task definition review is stale",
                review_path,
            )
        state = (
            DatasetPropertyState.SATISFIED
            if review.verdict == "satisfied"
            else DatasetPropertyState.NOT_SATISFIED
        )
        return _observation(
            state,
            f"the current prompt-to-reference audit is {review.verdict}",
            manifest,
            prompt,
            interface,
            review_path,
        )
    return _observation(
        DatasetPropertyState.SATISFIED,
        "the prompt and observable interface are present",
        manifest,
        prompt,
        interface,
    )



def derive_properties(
    package: Path,
    task: TaskSpec,
) -> dict[PropertyName, PropertyObservation]:
    return {
        PropertyName.SOURCE_RECORD: _source_record(package, task),
        PropertyName.BOUNDED_EXECUTION: _bounded_execution(package, task),
        PropertyName.BOUNDED_BEHAVIOR_COMPARISON: _bounded_behavior_comparison(
            package, task
        ),
        PropertyName.TASK_DEFINITION: _task_definition(package, task),
    }


def _task_record(manifest: Path) -> TaskPropertyRecord:
    raw = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    if "dataset_properties" not in raw:
        raise ValueError(f"{manifest.relative_to(ROOT)} lacks dataset_properties")
    task = load_model(manifest, TaskSpec)
    properties = derive_properties(package_root_from_manifest(manifest), task)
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
            f"{manifest.relative_to(ROOT)} dataset_properties differ from records: "
            f"{differences}"
        )
    return TaskPropertyRecord(
        task_id=task.task_id,
        manifest_path=manifest.relative_to(ROOT).as_posix(),
        manifest_sha256=sha256_file(manifest),
        domain=task.domain,
        category=task.category,
        split=task.split,
        has_liveness=task.has_liveness,
        properties=properties,
    )


def build_metadata(root: Path = ROOT) -> DatasetMetadata:
    records = [
        _task_record(path)
        for path in task_manifests(root / "dataset" / "tasks")
    ]
    summary = {}
    for name in PropertyName:
        counts = Counter(record.properties[name].state for record in records)
        summary[name] = PropertyStateCounts(
            **{state.value: counts[state] for state in DatasetPropertyState}
        )
    return DatasetMetadata(
        dataset_version="task-properties-v1",
        property_names=list(PropertyName),
        summary=summary,
        tasks=records,
    )


def render_metadata(metadata: DatasetMetadata) -> str:
    return yaml.safe_dump(
        metadata.model_dump(mode="json"),
        sort_keys=False,
        allow_unicode=True,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    rendered = render_metadata(build_metadata())
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
        ):
            print(
                f"dataset metadata become inconsistent: regenerate {args.output}",
                file=sys.stderr,
            )
            return 1
        print(f"dataset metadata is current: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
