"""Strict records for source-derived behavior suitability controls."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import Field

from tla_agent_bench.io import (
    directory_digest,
    load_model,
    named_content_digest,
)
from tla_agent_bench.models import ModelConfiguration, StrictModel, TaskSpec
from tla_agent_bench.scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    SCORED_TLAPLUS_JAR_SHA256,
    scored_profile_sha256,
)
from tla_agent_bench.task_package import (
    BOUNDED_BEHAVIOR_COMPARISON,
    README,
    TASK_MANIFEST,
)
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    load_behavior_contract,
    rewrite_source_as_candidate,
    source_closure_module_texts,
)
from tla_agent_bench.tla.modules import declared_module_name, dependency_closure


Digest = str
_DIGEST_PATTERN = r"^[0-9a-f]{64}$"
_DIRECTORY_DIGEST_PATTERN = r"^sha256:[0-9a-f]{64}$"


class BehaviorComparisonChecks(StrictModel):
    package_build: Literal[
        "pass", "fail", "resource_limit", "infrastructure_error"
    ]
    execution: Literal[
        "pass", "fail", "resource_limit", "infrastructure_error"
    ]
    multiple_state: Literal[
        "pass", "fail", "resource_limit", "infrastructure_error"
    ]
    required_behavior: Literal[
        "pass",
        "behavior_mismatch",
        "candidate_fault",
        "not_run",
        "resource_limit",
        "infrastructure_error",
    ]
    extra_behavior: Literal[
        "pass",
        "behavior_mismatch",
        "candidate_fault",
        "not_run",
        "resource_limit",
        "infrastructure_error",
    ]


class BehaviorComparisonProvenance(StrictModel):
    tlaplus_jar_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_profile_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_image: str = Field(pattern=r"^.+@sha256:[0-9a-f]{64}$")
    submission_digest: Digest = Field(
        pattern=_DIRECTORY_DIGEST_PATTERN
    )
    task_digest: Digest = Field(pattern=_DIRECTORY_DIGEST_PATTERN)


class BoundedBehaviorComparisonRecord(StrictModel):
    provenance: BehaviorComparisonProvenance
    checks: BehaviorComparisonChecks


def selected_small_configuration(task: TaskSpec) -> ModelConfiguration:
    """Return the same small configuration that the evaluator selects."""

    for configuration in task.configurations:
        if configuration.kind == "small":
            return configuration
    raise ValueError(f"{task.task_id} has no small configuration")


def source_control_text(package: Path, task: TaskSpec) -> str:
    """Build the exact source-derived positive-control module."""

    contract = load_behavior_contract(package)
    source = package / "upstream" / task.source_record.root
    return rewrite_source_as_candidate(
        source.read_text(encoding="utf-8"),
        contract,
        inherited_modules=source_closure_module_texts(task, package),
    )


def control_candidate_sha256(package: Path, task: TaskSpec) -> str:
    """Digest the generated positive-control module."""

    return hashlib.sha256(
        source_control_text(package, task).encode("utf-8")
    ).hexdigest()


def source_control_dependencies(
    package: Path,
    task: TaskSpec,
) -> dict[str, bytes]:
    """Return each exact non-root module in the pinned source closure.

    The Docker submission is flat because SANY resolves a module by its file
    name. Reject a missing or repeated declared name. Such a closure cannot
    form one unambiguous submission.
    """

    checkout = package / "upstream"
    root = (checkout / task.source_record.root).resolve()
    dependencies: dict[str, bytes] = {}
    for path in dependency_closure(
        checkout,
        task.source_record.root,
        module_search_paths=task.source_record.module_search_paths,
    ):
        if path.resolve() == root:
            continue
        content = path.read_bytes()
        module_name = declared_module_name(content.decode("utf-8"))
        if module_name is None:
            raise ValueError("a source dependency has no TLA+ module header")
        filename = f"{module_name}.tla"
        if filename in dependencies:
            raise ValueError("a source dependency module name is ambiguous")
        dependencies[filename] = content
    return dict(sorted(dependencies.items()))


def control_submission_contents(
    package: Path,
    task: TaskSpec,
) -> dict[str, bytes]:
    """Build every exact file that the Docker evaluator receives."""

    small = selected_small_configuration(task)
    public = (package / small.config).read_text(encoding="utf-8")
    # A public configuration may name its own initial predicate.
    entry = "".join(
        f"{keyword} {name}\n"
        for keyword, name in (("INIT", "Init"), ("NEXT", "Next"))
        if not re.search(rf"(?m)^\s*({keyword}|SPECIFICATION)\b", public)
    )
    dependencies = source_control_dependencies(package, task)
    manifest = (
        json.dumps(
            {
                "schema_version": "1.0",
                "entry_module": "Solution",
                "configurations": ["Solution.cfg"],
                "auxiliary_files": list(dependencies),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    return {
        "Solution.tla": source_control_text(package, task).encode("utf-8"),
        "Solution.cfg": (entry + "\n" + public).encode("utf-8"),
        "submission.json": manifest.encode("utf-8"),
        **dependencies,
    }


def write_control_submission(
    destination: Path,
    package: Path,
    task: TaskSpec,
) -> None:
    """Write the deterministic source-derived Docker submission."""

    for name, content in control_submission_contents(package, task).items():
        (destination / name).write_bytes(content)


def control_submission_digest(package: Path, task: TaskSpec) -> str:
    """Digest every byte and path in the deterministic Docker submission."""

    return named_content_digest(control_submission_contents(package, task).items())


def _repository_root(package: Path) -> Path:
    for directory in (package, *package.parents):
        if (directory / "pyproject.toml").is_file() and (
            directory / "src/tla_dataset_curator"
        ).is_dir():
            return directory
    raise ValueError(f"the task package is outside a curator repository: {package}")


def _normalize_control_task(task_root: Path) -> None:
    """Normalize derived task records in one private task copy."""

    (task_root / BOUNDED_BEHAVIOR_COMPARISON).unlink(missing_ok=True)

    from .rationales import synchronized_text as synchronized_rationale

    manifest = task_root / TASK_MANIFEST
    rationale = task_root / README
    rationale.write_text(synchronized_rationale(manifest), encoding="utf-8")


def stage_control_task(package: Path, destination: Path) -> TaskSpec:
    """Stage the stable task state that one positive control reads."""

    if destination.exists():
        raise ValueError(f"the control task destination exists: {destination}")
    repository = _repository_root(package.resolve())
    with tempfile.TemporaryDirectory(
        prefix=".tlabench-control-task-", dir=repository
    ) as raw:
        private_task = Path(raw) / package.name
        shutil.copytree(package, private_task, symlinks=True)
        _normalize_control_task(private_task)
        shutil.copytree(private_task, destination, symlinks=True)
    manifest = destination / TASK_MANIFEST
    return load_model(manifest, TaskSpec)


def control_task_digest(package: Path) -> str:
    """Digest the canonical no-record task that a control must read."""

    with tempfile.TemporaryDirectory(prefix="tlabench-control-task-") as raw:
        staged = Path(raw) / package.name
        stage_control_task(package, staged)
        return directory_digest(staged)


def current_provenance(
    package: Path,
    task: TaskSpec,
    *,
    evaluator_image: str,
    evaluator_submission_digest: str,
    control_input_task_digest: str,
    evaluator_task_digest: str,
) -> BehaviorComparisonProvenance:
    """Build the provenance that one current control record must carry."""

    canonical_task_digest = control_task_digest(package)
    if control_input_task_digest != canonical_task_digest:
        raise ValueError("the staged control task is not canonical")
    if evaluator_task_digest != canonical_task_digest:
        raise ValueError("the evaluator task digest does not match")
    submission_digest = control_submission_digest(package, task)
    if evaluator_submission_digest != submission_digest:
        raise ValueError("the evaluator submission digest does not match")
    return BehaviorComparisonProvenance(
        tlaplus_jar_sha256=SCORED_TLAPLUS_JAR_SHA256,
        evaluator_profile_sha256=scored_profile_sha256(),
        evaluator_image=evaluator_image,
        submission_digest=submission_digest,
        task_digest=canonical_task_digest,
    )


def record_is_current(
    record: BoundedBehaviorComparisonRecord,
    package: Path,
    task: TaskSpec,
) -> bool:
    """Return whether a strict record binds all current scoring inputs."""

    return bool(
        record.provenance.tlaplus_jar_sha256
        == SCORED_TLAPLUS_JAR_SHA256
        and record.provenance.evaluator_profile_sha256
        == scored_profile_sha256()
        and record.provenance.submission_digest
        == control_submission_digest(package, task)
        and record.provenance.task_digest
        == control_task_digest(package)
    )
