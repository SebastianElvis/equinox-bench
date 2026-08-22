"""Strict records for source-derived behavior suitability controls."""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from tla.semantics import read_module
from tla.signatures import parse_signature_parameters

from tla_agent_bench.interface import declared_interface
from tla_agent_bench.io import (
    directory_digest,
    load_model,
    named_content_digest,
    sha256_file,
)
from tla_agent_bench.models import ModelConfiguration, StrictModel, TaskSpec
from tla_agent_bench.scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    SCORED_TLAPLUS_JAR_SHA256,
    ScoredEvaluatorProfile,
    evaluator_code_sha256,
    scored_profile_sha256,
)
from tla_agent_bench.task_package import (
    BEHAVIOR_CONFIG,
    BOUNDED_BEHAVIOR_COMPARISON,
    README,
    SOURCE_ADAPTER,
    TASK_FILES,
    TASK_MANIFEST,
)
from tla_agent_bench.tla.behavior import (
    ModuleNames,
    ObservableBehaviorContract,
    render_source_candidate,
)
from tla_agent_bench.tla.modules import (
    declared_module_name,
    dependency_closure,
    stage1_input_digests,
)


Digest = str
_DIGEST_PATTERN = r"^[0-9a-f]{64}$"
_DIRECTORY_DIGEST_PATTERN = r"^sha256:[0-9a-f]{64}$"


class BehaviorComparisonInputs(StrictModel):
    source_record_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    interface_sha256: Digest | None = Field(default=None, pattern=_DIGEST_PATTERN)
    curator_model_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    source_adapter_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    behavior_config_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    small_configuration: ModelConfiguration
    task_files_digest: Digest = Field(pattern=_DIRECTORY_DIGEST_PATTERN)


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
        "not_run",
        "resource_limit",
        "infrastructure_error",
    ]
    extra_behavior: Literal[
        "pass",
        "behavior_mismatch",
        "not_run",
        "resource_limit",
        "infrastructure_error",
    ]


class BehaviorComparisonProvenance(StrictModel):
    tlaplus_jar_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_code_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_profile_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_image: str = Field(pattern=r"^.+@sha256:[0-9a-f]{64}$")
    evaluator_image_source_commit: str = Field(pattern=r"^[0-9a-f]{40}$")
    evaluator_image_code_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_image_rootfs_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_image_runtime_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    control_writer_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    control_candidate_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    control_submission_digest: Digest = Field(
        pattern=_DIRECTORY_DIGEST_PATTERN
    )
    evaluator_submission_digest: Digest = Field(
        pattern=_DIRECTORY_DIGEST_PATTERN
    )
    control_task_digest: Digest = Field(pattern=_DIRECTORY_DIGEST_PATTERN)
    control_input_task_digest: Digest = Field(pattern=_DIRECTORY_DIGEST_PATTERN)
    evaluator_task_digest: Digest = Field(pattern=_DIRECTORY_DIGEST_PATTERN)

    @model_validator(mode="after")
    def submission_digests_match(self) -> BehaviorComparisonProvenance:
        """Require the evaluator to report the exact submitted file set."""

        if self.evaluator_submission_digest != self.control_submission_digest:
            raise ValueError("the evaluator submission digest does not match")
        if self.evaluator_task_digest != self.control_input_task_digest:
            raise ValueError("the evaluator input task digest does not match")
        return self


class BoundedBehaviorComparisonRecord(StrictModel):
    schema_version: Literal["3.0"] = "3.0"
    kind: Literal["source_derived_bounded_behavior_comparison"] = (
        "source_derived_bounded_behavior_comparison"
    )
    task_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    inputs: BehaviorComparisonInputs
    profile: ScoredEvaluatorProfile
    provenance: BehaviorComparisonProvenance
    comparison_method: Literal[
        "shared_complete_state_monitor",
        "finite_observable_trace_language_inclusion",
    ]
    checks: BehaviorComparisonChecks


def behavior_comparison_inputs(
    package: Path,
    task: TaskSpec,
) -> BehaviorComparisonInputs:
    """Digest the package inputs that define one behavior comparison."""

    inputs = stage1_input_digests(task, package)
    adapter = package / SOURCE_ADAPTER
    config = package / BEHAVIOR_CONFIG
    small = selected_small_configuration(task)
    return BehaviorComparisonInputs(
        **inputs,
        source_adapter_sha256=sha256_file(adapter),
        behavior_config_sha256=sha256_file(config),
        small_configuration=small,
        task_files_digest=directory_digest(
            package / TASK_FILES,
            include_runtime_artifacts=True,
        ),
    )


def selected_small_configuration(task: TaskSpec) -> ModelConfiguration:
    """Return the same small configuration that the evaluator selects."""

    for configuration in task.configurations:
        if configuration.kind == "small":
            return configuration
    raise ValueError(f"{task.task_id} has no small configuration")


def source_control_text(package: Path, task: TaskSpec) -> str:
    """Build the exact source-derived positive-control module."""

    contract = load_model(package / SOURCE_ADAPTER, ObservableBehaviorContract)
    source = package / "upstream" / task.source_record.root
    dependencies = dependency_closure(
        package / "upstream",
        task.source_record.root,
        module_search_paths=task.source_record.module_search_paths,
    )
    semantics = read_module(
        source,
        search_paths=tuple(dict.fromkeys(path.parent for path in dependencies)),
    )
    root = semantics.root_module()
    definitions = {item.name: item for item in root.definitions}
    definitions.update({item.name: item for item in root.own_definitions()})
    public = declared_interface(package)
    if public is None:
        raise ValueError("the source control requires a public interface")
    public_operators = {
        parse_signature_parameters(value)[0]: len(
            parse_signature_parameters(value)[1]
        )
        for value in [*public.actions, *public.operators]
    }
    candidate = render_source_candidate(
        contract,
        operator_arities={name: item.arity for name, item in definitions.items()},
        operator_parameters={
            name: item.parameters for name, item in definitions.items()
        },
        public_constants=public.constants,
        public_operators=public_operators,
        source_state_variables=root.variables,
        source_names=ModuleNames(
            constants=frozenset(root.constants),
            definitions=frozenset(definitions),
            nullary_definitions=frozenset(
                name for name, item in definitions.items() if item.arity == 0
            ),
        ),
    )
    extended = (
        list(dict.fromkeys(["TLC", "Naturals", *contract.config_scope_extends]))
        if contract.config_scope_operators
        or contract.config_scope_exported_operators
        else contract.config_scope_extends
    )
    if extended:
        header_end = candidate.index("\n") + 1
        candidate = (
            candidate[:header_end]
            + "EXTENDS "
            + ", ".join(extended)
            + "\n"
            + candidate[header_end:]
        )
    missing_constants = sorted(
        set(contract.config_scope_constants).union(contract.config_model_values)
        - set(contract.constants)
        - set(public.constants)
    )
    scope = [f"CONSTANTS {', '.join(missing_constants)}"] if missing_constants else []
    scope.extend(
        f"{name}"
        + (
            f"({', '.join(contract.config_scope_operator_parameters[name])})"
            if name in contract.config_scope_operator_parameters
            else ""
        )
        + f" == {expression}"
        for name, expression in contract.config_scope_operators.items()
    )
    if scope:
        start = candidate.index("Source == INSTANCE")
        candidate = (
            candidate[:start]
            + "\n\n".join(scope)
            + "\n\n"
            + candidate[start:]
        )
    return candidate


def control_candidate_sha256(package: Path, task: TaskSpec) -> str:
    """Digest the generated positive-control module."""

    return hashlib.sha256(
        source_control_text(package, task).encode("utf-8")
    ).hexdigest()


def source_control_dependencies(
    package: Path,
    task: TaskSpec,
) -> dict[str, bytes]:
    """Return each source module that the positive control imports.

    The Docker submission is flat because SANY resolves a module by its file
    name. Reject a missing or repeated declared name. Such a closure cannot
    form one unambiguous submission.
    """

    checkout = package / "upstream"
    dependencies: dict[str, bytes] = {}
    for path in dependency_closure(
        checkout,
        task.source_record.root,
        module_search_paths=task.source_record.module_search_paths,
    ):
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
        "Solution.cfg": (
            "INIT Init\nNEXT Next\n\n"
            + (package / small.config).read_text(encoding="utf-8")
        ).encode("utf-8"),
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

    # Import here to keep the property derivation modules free of an import
    # cycle. The call occurs only after this module is fully loaded.
    from .rationales import synchronized_text as synchronized_rationale
    from .sync_properties import synchronized_text as synchronized_properties

    manifest = task_root / TASK_MANIFEST
    manifest.write_text(synchronized_properties(manifest), encoding="utf-8")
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


def control_writer_code_sha256(repository: Path) -> str:
    """Digest the curator code that defines and writes control evidence."""

    files = (
        repository / "src/tla_dataset_curator/behavior_suitability.py",
        repository / "src/tla_dataset_curator/calibrate_reference_candidates.py",
        repository / "src/tla_dataset_curator/amend_behavior_records.py",
    )
    if not all(path.is_file() for path in files):
        raise ValueError("control writer source files are missing")
    digest = named_content_digest(
        (
            path.relative_to(repository).as_posix(),
            path.read_bytes(),
        )
        for path in files
    )
    return digest.removeprefix("sha256:")


def current_provenance(
    package: Path,
    task: TaskSpec,
    *,
    repository: Path,
    evaluator_image: str,
    evaluator_image_source_commit: str,
    evaluator_image_code_sha256: str,
    evaluator_image_rootfs_sha256: str,
    evaluator_image_runtime_sha256: str,
    evaluator_submission_digest: str,
    control_input_task_digest: str,
    evaluator_task_digest: str,
) -> BehaviorComparisonProvenance:
    """Build the provenance that one current control record must carry."""

    canonical_task_digest = control_task_digest(package)
    if control_input_task_digest != canonical_task_digest:
        raise ValueError("the staged control task is not canonical")
    return BehaviorComparisonProvenance(
        tlaplus_jar_sha256=SCORED_TLAPLUS_JAR_SHA256,
        evaluator_code_sha256=evaluator_code_sha256(repository),
        evaluator_profile_sha256=scored_profile_sha256(),
        evaluator_image=evaluator_image,
        evaluator_image_source_commit=evaluator_image_source_commit,
        evaluator_image_code_sha256=evaluator_image_code_sha256,
        evaluator_image_rootfs_sha256=evaluator_image_rootfs_sha256,
        evaluator_image_runtime_sha256=evaluator_image_runtime_sha256,
        control_writer_sha256=control_writer_code_sha256(repository),
        control_candidate_sha256=control_candidate_sha256(package, task),
        control_submission_digest=control_submission_digest(package, task),
        evaluator_submission_digest=evaluator_submission_digest,
        control_task_digest=canonical_task_digest,
        control_input_task_digest=control_input_task_digest,
        evaluator_task_digest=evaluator_task_digest,
    )


def record_is_current(
    record: BoundedBehaviorComparisonRecord,
    package: Path,
    task: TaskSpec,
    *,
    repository: Path,
) -> bool:
    """Return whether a strict record binds all current scoring inputs."""

    return bool(
        record.task_id == task.task_id
        and record.inputs == behavior_comparison_inputs(package, task)
        and record.profile == SCORED_EVALUATOR_PROFILE
        and record.provenance.tlaplus_jar_sha256
        == SCORED_TLAPLUS_JAR_SHA256
        and record.provenance.evaluator_code_sha256
        == evaluator_code_sha256(repository)
        and record.provenance.evaluator_profile_sha256
        == scored_profile_sha256()
        and record.provenance.evaluator_image_code_sha256
        == evaluator_code_sha256(repository)
        and record.provenance.control_writer_sha256
        == control_writer_code_sha256(repository)
        and record.provenance.control_candidate_sha256
        == control_candidate_sha256(package, task)
        and record.provenance.control_submission_digest
        == control_submission_digest(package, task)
        and record.provenance.control_task_digest
        == control_task_digest(package)
    )
