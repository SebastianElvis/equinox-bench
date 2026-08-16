"""Strict records for source-derived behavior suitability controls."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from pydantic import Field

from tla_agent_bench.io import sha256_file
from tla_agent_bench.models import StrictModel, TaskSpec
from tla_agent_bench.scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    SCORED_TLAPLUS_JAR_SHA256,
    ScoredEvaluatorProfile,
    evaluator_code_sha256,
    scored_profile_sha256,
)
from tla_agent_bench.task_package import BEHAVIOR_CONFIG, SOURCE_ADAPTER
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    rewrite_source_as_candidate,
    source_closure_module_texts,
)
from tla_agent_bench.io import load_model
from tla_agent_bench.tla.modules import stage1_input_digests


Digest = str
_DIGEST_PATTERN = r"^[0-9a-f]{64}$"


class BehaviorComparisonInputs(StrictModel):
    source_record_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    interface_sha256: Digest | None = Field(default=None, pattern=_DIGEST_PATTERN)
    curator_model_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    source_adapter_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    behavior_config_sha256: Digest = Field(pattern=_DIGEST_PATTERN)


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
        "pass", "behavior_mismatch", "resource_limit", "infrastructure_error"
    ]
    extra_behavior: Literal[
        "pass", "behavior_mismatch", "resource_limit", "infrastructure_error"
    ]


class BehaviorComparisonProvenance(StrictModel):
    tlaplus_jar_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_code_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_profile_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    evaluator_image: str = Field(pattern=r"^.+@sha256:[0-9a-f]{64}$")
    evaluator_image_code_sha256: Digest = Field(pattern=_DIGEST_PATTERN)
    control_candidate_sha256: Digest = Field(pattern=_DIGEST_PATTERN)


class BoundedBehaviorComparisonRecord(StrictModel):
    schema_version: Literal["2.0"] = "2.0"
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
    return BehaviorComparisonInputs(
        **inputs,
        source_adapter_sha256=sha256_file(adapter),
        behavior_config_sha256=sha256_file(config),
    )


def source_control_text(package: Path, task: TaskSpec) -> str:
    """Build the exact source-derived positive-control module."""

    contract = load_model(package / SOURCE_ADAPTER, ObservableBehaviorContract)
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


def current_provenance(
    package: Path,
    task: TaskSpec,
    *,
    repository: Path,
    evaluator_image: str,
    evaluator_image_code_sha256: str,
) -> BehaviorComparisonProvenance:
    """Build the provenance that one current control record must carry."""

    return BehaviorComparisonProvenance(
        tlaplus_jar_sha256=SCORED_TLAPLUS_JAR_SHA256,
        evaluator_code_sha256=evaluator_code_sha256(repository),
        evaluator_profile_sha256=scored_profile_sha256(),
        evaluator_image=evaluator_image,
        evaluator_image_code_sha256=evaluator_image_code_sha256,
        control_candidate_sha256=control_candidate_sha256(package, task),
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
        and record.provenance.control_candidate_sha256
        == control_candidate_sha256(package, task)
    )
