"""Render the paper result macros from the audited public records.

The paper prints no literal count. Every number reaches a section through one
macro that this module writes, so a claim in the text cannot drift from the
records. The module validates the records against each other first and raises
rather than writing a macro that two records disagree on.

The macros group by finding. The capability macros read the run table and the
process record. The task macros read the task features and the protocol
families. The confirmation macros read the focused repeated-execution record.
"""

from __future__ import annotations

import json
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import median
from typing import Any, Callable

from tla_agent_bench.report.statistics import (
    phi_coefficient,
    sign_test,
    wilson_interval,
)

from .families import protocol_families
from .outcomes import five_check_pass
from .repeat import parse_repeat_robustness

PRIMARY_MODELS = {
    "claude-opus-5": "Opus",
    "claude-sonnet-5": "Sonnet",
    "gpt-5.6-sol": "Sol",
    "gpt-5.6-terra": "Terra",
}
MODELS = {
    **PRIMARY_MODELS,
    "zai-coding-plan/glm-5.3": "GLM",
}

#: The paper compares the two strongest agents with the other three, and the
#: two strongest agents with each other. Each side pools its agents' attempts.
AGENT_COMPARISONS = (
    ("StrongOther", ("claude-opus-5", "gpt-5.6-sol"),
     ("claude-sonnet-5", "gpt-5.6-terra", "zai-coding-plan/glm-5.3")),
    ("OpusSol", ("claude-opus-5",), ("gpt-5.6-sol",)),
)

CHECK_ORDER = (
    ("package_build", "Build"),
    ("execution", "Execution"),
    ("multiple_state", "MultipleState"),
    ("required_behavior", "RequiredBehavior"),
    ("extra_behavior", "ExtraBehavior"),
)

#: The three gates that a candidate passes before a behavior gate tests
#: acceptance. `CHECK_ORDER` reads the five checks as one ladder, which counts
#: the second behavior direction only over the runs that passed the first one.
#: The gate macros below instead apply each direction to the runs that pass
#: these three, so the two direction counts share one input set.
PREREQUISITE_STAGE = 3

#: The executor uses the first three names. The public record reader also
#: accepts ``wall_time`` as the old spelling of ``wall_time_limit``.
GENERATION_LIMIT_TERMINATIONS = frozenset(
    {
        "token_limit",
        "tool_call_limit",
        "wall_time",
        "wall_time_limit",
        "output_token_limit",
    }
)


#: The record that each `generate` input reads, under the file name that the
#: evidence release publishes. The entry point derives one option from each.
RECORD_INPUTS = {
    "audit": "clean-evaluation-audit.json",
    "findings": "clean-task-mix-findings.json",
    "insights": "clean-agent-behavior-insights.json",
    "runs": "clean-evaluation-runs.json",
    "glm_runs": "glm53/evaluation-runs.json",
    "process": "clean-agent-process.json",
    "structure": "clean-candidate-structure.json",
    "positive_controls": "reference-calibration.json",
    "negative_controls": "behavior-control-calibration.json",
    "confirmation": "rq3-repeat-results.json",
    "encoding_audit": "../../dataset/observable-encoding-audit.json",
}

#: The August prompt audit that bound each audited prompt to its hash.
PROMPT_AUDIT = Path(__file__).resolve().parents[2] / "dataset/equinox-prompt-audit.yaml"


def _encoding_macros(record: dict[str, Any]) -> list[str]:
    """Return the observable-encoding release-check counts.

    A task passes when the check finds no unstated alias role, string value,
    or record field. The revised count reads the prompt audit, which keeps the
    earlier digest of each revised prompt.
    """

    import yaml

    rows = [
        _mapping(row, "encoding record")
        for row in _list(record.get("records"), "encoding_audit.records")
    ]
    audit = yaml.safe_load(PROMPT_AUDIT.read_text(encoding="utf-8"))
    revised = len(_mapping(audit.get("revised_after_encoding_check"), "revised prompts"))

    def gaps(row: dict[str, Any]) -> int:
        return (
            len(row.get("unnamed_aliases") or [])
            + len(row.get("unstated_literals") or {})
            + len(row.get("unstated_fields") or {})
        )

    return [
        _macro("EncodingCheckedTasks", len(rows)),
        _macro(
            "EncodingEnumeratedTasks",
            sum(row.get("graph") == "complete" for row in rows),
        ),
        _macro(
            "EncodingSourceTextTasks",
            sum(row.get("graph") == "source_text" for row in rows),
        ),
        _macro(
            "EncodingOpenTasks",
            sum(gaps(row) > 0 and row.get("graph") == "complete" for row in rows),
        ),
        _macro("EncodingRevisedPrompts", revised),
    ]


def load_record(path: Path) -> dict[str, Any]:
    """Return one public record, or raise when the file is not an object."""

    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected an object in {path}")
    return value


def _mapping(value: object, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"expected an object at {location}")
    return value


def _list(value: object, location: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"expected a list at {location}")
    return value


def _integer(value: object, location: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"expected an integer at {location}")
    return value


def _number(value: object, location: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"expected a number at {location}")
    return float(value)


def _format_number(value: float) -> str:
    if value.is_integer():
        return f"{int(value):,}"
    return f"{value:,.1f}"


def _macro(name: str, value: object) -> str:
    return f"\\newcommand{{\\{name}}}{{{value}}}"


def _confirmation_macros(record: dict[str, Any]) -> list[str]:
    """Return macros from one complete confirmation result record."""

    if record.get("schema_version") != "1.0":
        raise ValueError("the confirmation schema version is not 1.0")
    if record.get("kind") != "rq3_repeat_experiment_results":
        raise ValueError("the confirmation record has an incorrect kind")

    overall = _mapping(record.get("overall"), "confirmation overall")
    strata = _mapping(record.get("by_stratum"), "confirmation by_stratum")
    stable = _mapping(strata.get("stable_gate"), "confirmation stable_gate")
    mixed = _mapping(strata.get("mixed_gate"), "confirmation mixed_gate")
    equivalence = _mapping(
        overall.get("equivalence_stage"), "confirmation overall.equivalence_stage"
    )
    outcomes = _mapping(
        overall.get("outcome_class_counts"), "confirmation overall.outcome_class_counts"
    )
    values = {
        "ConfirmationTasks": _integer(overall.get("tasks"), "confirmation overall.tasks"),
        "ConfirmationAttempts": _integer(
            record.get("confirmation_attempts"), "confirmation confirmation_attempts"
        ),
        "ConfirmationRepeatedFailureTasks": _integer(
            overall.get("repeated_failure_tasks"),
            "confirmation overall.repeated_failure_tasks",
        ),
        "ConfirmationRecoveredTasks": _integer(
            overall.get("recovered_tasks"), "confirmation overall.recovered_tasks"
        ),
        "ConfirmationStableGateTasks": _integer(
            stable.get("tasks"), "confirmation stable_gate.tasks"
        ),
        "ConfirmationStableGateEvaluableTasks": _integer(
            stable.get("gate_evaluable_tasks"),
            "confirmation stable_gate.gate_evaluable_tasks",
        ),
        "ConfirmationRepeatedOriginalGateTasks": _integer(
            stable.get("repeated_original_gate_tasks"),
            "confirmation stable_gate.repeated_original_gate_tasks",
        ),
        "ConfirmationMixedGateTasks": _integer(
            mixed.get("tasks"), "confirmation mixed_gate.tasks"
        ),
        "ConfirmationMixedGateEvaluableTasks": _integer(
            mixed.get("gate_evaluable_tasks"),
            "confirmation mixed_gate.gate_evaluable_tasks",
        ),
        "ConfirmationConvergedGateTasks": _integer(
            mixed.get("converged_gate_tasks"),
            "confirmation mixed_gate.converged_gate_tasks",
        ),
        "ConfirmationRuns": sum(
            _integer(count, "confirmation outcome count") for count in outcomes.values()
        ),
        "ConfirmationIdenticalOutcomeTasks": _integer(
            overall.get("identical_outcome_tasks"),
            "confirmation overall.identical_outcome_tasks",
        ),
        "ConfirmationEquivalenceRuns": _integer(
            equivalence.get("runs"), "confirmation overall.equivalence_stage.runs"
        ),
        "ConfirmationExtraBehaviorFailures": _integer(
            equivalence.get("extra_behavior_failures"),
            "confirmation overall.equivalence_stage.extra_behavior_failures",
        ),
        "ConfirmationRequiredBehaviorFailures": _integer(
            equivalence.get("required_behavior_failures"),
            "confirmation overall.equivalence_stage.required_behavior_failures",
        ),
        "ConfirmationExtraBehaviorOnlyRuns": _integer(
            outcomes.get("extra-behavior check fails", 0),
            "confirmation overall.outcome_class_counts",
        ),
        "ConfirmationBothBehaviorFailures": _integer(
            outcomes.get("both behavior checks fail", 0),
            "confirmation overall.outcome_class_counts",
        ),
        "ConfirmationInvalidSubmissions": _integer(
            outcomes.get("invalid submission", 0),
            "confirmation overall.outcome_class_counts",
        ),
        "ConfirmationBuildFailures": _integer(
            outcomes.get("build fails", 0),
            "confirmation overall.outcome_class_counts",
        ),
        "ConfirmationExecutionFailures": _integer(
            outcomes.get("execution fails", 0),
            "confirmation overall.outcome_class_counts",
        ),
        "ConfirmationUnverifiedTaskDigests": _integer(
            record.get("unverified_task_digest_attempts"),
            "confirmation unverified_task_digest_attempts",
        ),
    }
    if any(value < 0 for value in values.values()):
        raise ValueError("the confirmation record contains a negative count")
    if values["ConfirmationAttempts"] < 1:
        raise ValueError("the confirmation attempt count must be positive")
    if (
        values["ConfirmationRepeatedFailureTasks"]
        + values["ConfirmationRecoveredTasks"]
        != values["ConfirmationTasks"]
    ):
        raise ValueError("the confirmation outcome counts do not cover the tasks")
    if (
        values["ConfirmationStableGateTasks"] + values["ConfirmationMixedGateTasks"]
        != values["ConfirmationTasks"]
    ):
        raise ValueError("the confirmation strata do not cover the tasks")
    if (
        values["ConfirmationStableGateEvaluableTasks"]
        > values["ConfirmationStableGateTasks"]
        or values["ConfirmationMixedGateEvaluableTasks"]
        > values["ConfirmationMixedGateTasks"]
        or values["ConfirmationRepeatedOriginalGateTasks"]
        > values["ConfirmationStableGateEvaluableTasks"]
        or values["ConfirmationConvergedGateTasks"]
        > values["ConfirmationMixedGateEvaluableTasks"]
    ):
        raise ValueError("a confirmation gate count exceeds its denominator")
    runs = values["ConfirmationTasks"] * values["ConfirmationAttempts"]
    if values["ConfirmationRuns"] != runs:
        raise ValueError("the confirmation outcome classes do not cover the attempts")
    if values["ConfirmationEquivalenceRuns"] > runs:
        raise ValueError("the confirmation equivalence run count exceeds the attempt count")
    if (
        values["ConfirmationExtraBehaviorFailures"] > values["ConfirmationEquivalenceRuns"]
        or values["ConfirmationRequiredBehaviorFailures"]
        > values["ConfirmationEquivalenceRuns"]
        or values["ConfirmationExtraBehaviorOnlyRuns"]
        + values["ConfirmationBothBehaviorFailures"]
        != values["ConfirmationExtraBehaviorFailures"]
    ):
        raise ValueError("a confirmation equivalence count exceeds its denominator")
    if values["ConfirmationIdenticalOutcomeTasks"] > values["ConfirmationTasks"]:
        raise ValueError("the confirmation identical outcome count exceeds the task count")
    if values["ConfirmationUnverifiedTaskDigests"] > (
        values["ConfirmationTasks"] * values["ConfirmationAttempts"]
    ):
        raise ValueError("the confirmation digest count exceeds the attempt count")
    return [_macro(name, value) for name, value in values.items()]


def _official_pass(record: dict[str, Any]) -> bool:
    """Return the five-check outcome that the revised paper reports."""

    return five_check_pass(record)


def _group_key(row: dict[str, Any]) -> tuple[str, str]:
    """Return the agent--task key of one run, as `_attempt_groups` builds it."""

    return (str(row.get("model")), str(row.get("task")))


def _format_p(value: float) -> str:
    """Print a p-value relation, such as `=0.0052` or `<0.001`, in math mode."""

    return r"$<0.001$" if value < 0.001 else f"$={value:.2g}$"


def _format_rate(rows: list[dict[str, Any]]) -> str:
    """Print the pass share of process rows as a percentage."""

    if not rows:
        raise ValueError("a process rate needs at least one run")
    return f"{100 * sum(row.get('outcome') == 'passed' for row in rows) / len(rows):.1f}"


def _attempt_groups(
    rows: list[dict[str, Any]],
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    """Group the runs by agent and task. One group is one pass@k unit."""

    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (str(row.get("model")), str(row.get("task")))
        groups.setdefault(key, []).append(row)
    return groups


def _complete_attempt_groups(
    rows: list[dict[str, Any]], attempts: int,
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    """Return planned groups with the required number of distinct seeds."""

    complete = {}
    for key, planned in _attempt_groups(rows).items():
        seeds = {_integer(row.get("seed"), f"{key[0]} seed") for row in planned}
        if len(planned) == attempts and len(seeds) == attempts:
            complete[key] = planned
    return complete


def _campaign_attempts(rows: list[dict[str, Any]]) -> int:
    """Return the attempt count that every agent and task shares.

    The paper states one pass@k, so the campaign must run the same number of
    attempts everywhere. A ragged matrix raises here instead of reaching a
    macro that hides it.
    """

    groups = _attempt_groups(rows)
    if not groups:
        raise ValueError("the run record contains no runs")
    sizes = {len(group) for group in groups.values()}
    if len(sizes) != 1:
        raise ValueError(
            "the campaign does not run the same attempt count on every task"
        )
    attempts = sizes.pop()
    for key, group in groups.items():
        seeds = {_integer(row.get("seed"), f"{key[0]} seed") for row in group}
        if len(seeds) != attempts:
            raise ValueError(f"{key[0]} repeats a run seed on {key[1]}")
    return attempts


def _leading_model(
    groups: dict[tuple[str, str], list[dict[str, Any]]],
) -> tuple[str, int]:
    """Return the first actual leader and the number of tied leaders."""

    solved = {
        model: sum(
            any(_official_pass(row) for row in group)
            for (group_model, _task), group in groups.items()
            if group_model == model
        )
        for model in MODELS
    }
    maximum = max(solved.values())
    leaders = [model for model in MODELS if solved[model] == maximum]
    return leaders[0], len(leaders)


def _signed_percentage_gap(left: float, right: float) -> float:
    """Return left minus right in percentage points."""

    return 100 * (left - right)


def _passes_through(record: dict[str, Any], stage: int) -> bool:
    checks = _mapping(record.get("checks"), "run checks")
    return all(
        checks.get(check) == "pass" for check, _ in CHECK_ORDER[:stage]
    )


def _gate_passes(record: dict[str, Any], check: str) -> bool:
    checks = _mapping(record.get("checks"), "run checks")
    return checks.get(check) == "pass"


def _behavior_gates(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Count each behavior direction over one shared input set."""

    admitted = [row for row in rows if _passes_through(row, PREREQUISITE_STAGE)]
    required = sum(_gate_passes(row, "required_behavior") for row in admitted)
    extra = sum(_gate_passes(row, "extra_behavior") for row in admitted)
    both = sum(
        _gate_passes(row, "required_behavior")
        and _gate_passes(row, "extra_behavior")
        for row in admitted
    )
    # Each mixed class carries the name of the direction that fails.
    return {
        "admitted": len(admitted),
        "required": required,
        "extra": extra,
        "equivalence": both,
        "admitted_extra": required - both,
        "omitted_source": extra - both,
        "bidirectional": len(admitted) - required - extra + both,
    }


#: The two verdicts that a behavior direction returns when it completes the
#: comparison. Any other value means that the direction produced no verdict.
BEHAVIOR_VERDICTS = ("pass", "behavior_mismatch")


def _control_verdicts(record: dict[str, Any]) -> dict[str, Any]:
    """Return the direction verdicts that a control record observed."""

    observed = record.get("observed_verdicts")
    if observed is None:
        return {}
    return _mapping(observed, "control observed_verdicts")


def _control_decided(record: dict[str, Any]) -> bool:
    """True when the comparison decided the control.

    A record of schema 2.0 states its outcome. An earlier record is decided
    when at least one direction returned a verdict.
    """

    if "outcome" in record:
        return record["outcome"] in ("rejected", "missed")
    return any(
        verdict in BEHAVIOR_VERDICTS
        for verdict in _control_verdicts(record).values()
    )


def _median(rows: list[dict[str, Any]], key: str) -> float:
    values = [_number(row.get(key), f"run.{key}") for row in rows]
    if not values:
        raise ValueError(f"cannot calculate a median for run.{key}")
    return float(median(values))


def _format_median(rows: list[dict[str, Any]], key: str) -> str:
    """Format a median, or state that an empty group has no value."""

    if not rows:
        return "not applicable"
    return _format_number(_median(rows, key))


def _feature_group(
    *,
    rows: list[dict[str, Any]],
    features: dict[str, dict[str, Any]],
    predicate: Callable[[dict[str, Any]], bool],
    attempts: int = 3,
) -> dict[str, float | int]:
    tasks = {task for task, feature in features.items() if predicate(feature)}
    group_rows = [row for row in rows if str(row.get("task")) in tasks]
    groups = _complete_attempt_groups(group_rows, attempts)
    complete_rows = [row for group in groups.values() for row in group]
    passes = sum(_official_pass(row) for row in complete_rows)
    solved = sum(any(_official_pass(row) for row in group) for group in groups.values())
    return {
        "tasks": len(tasks),
        "runs": len(complete_rows),
        "passes": passes,
        "groups": len(groups),
        "solved": solved,
        "rate": solved / len(groups),
    }


def _task_outcome_counts(
    groups: dict[tuple[str, str], list[dict[str, Any]]],
    tasks: set[str],
) -> tuple[int, int, int]:
    """Count tasks that all, some, or no agents solve."""

    passers = {
        task: sum(
            any(_official_pass(row) for row in group)
            for (model, group_task), group in groups.items()
            if group_task == task and model in MODELS
        )
        for task in tasks
    }
    always = sum(value == len(MODELS) for value in passers.values())
    never = sum(value == 0 for value in passers.values())
    return always, len(tasks) - always - never, never


def generate(
    *,
    audit: dict[str, Any],
    findings: dict[str, Any],
    insights: dict[str, Any],
    runs: dict[str, Any],
    glm_runs: dict[str, Any],
    process: dict[str, Any],
    structure: dict[str, Any],
    positive_controls: dict[str, Any],
    negative_controls: dict[str, Any],
    confirmation: dict[str, Any],
    encoding_audit: dict[str, Any] | None = None,
    preview: bool = False,
) -> str:
    """Return a validated LaTe macro file.

    The paper retains the full planned matrix for audit counts. Attempt-level
    measures use eligible attempts. Pass@k uses all planned task groups.
    """

    if audit.get("valid") is not True:
        raise ValueError("the clean evaluation audit is not valid")

    primary_run_count = _integer(audit.get("run_count"), "audit.run_count")
    primary_run_rows = [
        _mapping(row, "evaluation run")
        for row in _list(runs.get("runs"), "runs.runs")
    ]
    if len(primary_run_rows) != primary_run_count:
        raise ValueError("the public run count does not match the audit")

    primary_evaluator_errors = sum(
        row.get("evaluator_error") is not None for row in primary_run_rows
    )
    if primary_evaluator_errors != _integer(
        audit.get("evaluator_infrastructure_errors"),
        "audit.evaluator_infrastructure_errors",
    ):
        raise ValueError("the evaluator error count does not match the audit")
    glm_run_rows = [
        _mapping(row, "GLM evaluation run")
        for row in _list(glm_runs.get("runs"), "glm_runs.runs")
    ]
    if _integer(glm_runs.get("run_count"), "glm_runs.run_count") != len(
        glm_run_rows
    ):
        raise ValueError(
            "the OpenCode + GLM-5.3 run count does not match its record"
        )
    run_rows = primary_run_rows + glm_run_rows
    identities = {
        (str(row.get("model")), str(row.get("task")), int(row.get("seed") or 0))
        for row in run_rows
    }
    if len(identities) != len(run_rows):
        raise ValueError("the combined run record has duplicate identities")
    run_count = len(run_rows)
    evaluator_errors = sum(row.get("evaluator_error") is not None for row in run_rows)
    eligible_rows = [
        row
        for row in run_rows
        if row.get("eligible_for_official_score") is not False
    ]
    eligible_count = len(eligible_rows)
    passes = sum(_official_pass(row) for row in eligible_rows)

    task_count = _integer(findings.get("task_count"), "findings.task_count")
    raw_features = _list(findings.get("task_features"), "findings.task_features")
    features: dict[str, dict[str, Any]] = {}
    for raw_feature in raw_features:
        feature = _mapping(raw_feature, "task feature")
        task = str(feature.get("task_id"))
        if task in features:
            raise ValueError(f"duplicate task feature for {task}")
        features[task] = feature
    if len(features) != task_count:
        raise ValueError("the task feature count does not match the task count")

    attempts = _campaign_attempts(run_rows)
    planned_groups = _attempt_groups(run_rows)
    campaign_groups = _complete_attempt_groups(run_rows, attempts)
    solved_groups = sum(
        any(_official_pass(row) for row in group)
        for group in campaign_groups.values()
    )
    if len(campaign_groups) != len(planned_groups):
        raise ValueError("each planned group must contain every attempt identity")
    repeat = {
        record.name: record
        for record in parse_repeat_robustness({"runs": run_rows}, tuple(MODELS))
    }
    for model in MODELS:
        model_rows = [row for row in run_rows if row.get("model") == model]
        if len(model_rows) != task_count * attempts:
            raise ValueError(
                f"{model} does not have {attempts} runs for each task"
            )
        model_tasks = {str(row.get("task")) for row in model_rows}
        if model_tasks != set(features):
            raise ValueError(f"{model} does not use the complete task set")
        model_groups = [
            group
            for (group_model, _), group in campaign_groups.items()
            if group_model == model
        ]
        if len(model_groups) != task_count:
            raise ValueError(f"the task-group count for {model} does not match")

    process_rows = [
        _mapping(row, "process run")
        for row in _list(process.get("run_records"), "process.run_records")
    ]
    if len(process_rows) != primary_run_count:
        raise ValueError("the process record does not cover the planned matrix")
    positive = _list(positive_controls.get("records"), "positive controls")
    negative = _list(negative_controls.get("records"), "negative controls")
    positive_built = sum(
        _mapping(record, "positive control").get("buildable", True) is True
        for record in positive
    )
    positive_assessed = sum(
        _mapping(record, "positive control").get(
            "behavior_equivalence_assessed"
        )
        is True
        for record in positive
    )
    positive_passed = sum(
        _mapping(record, "positive control").get("behavior_pass") is True
        for record in positive
    )
    positive_failed_tasks = {
        str(_mapping(record, "positive control").get("task"))
        for record in positive
        if _mapping(record, "positive control").get(
            "behavior_equivalence_assessed"
        )
        is True
        and _mapping(record, "positive control").get("behavior_pass") is not True
    }
    positive_failed_runs = sum(
        str(row.get("task")) in positive_failed_tasks for row in run_rows
    )
    negative_records = [
        _mapping(record, "negative control") for record in negative
    ]
    negative_detected = sum(
        record.get("detected") is True for record in negative_records
    )
    # A control that returns no direction verdict measures the evaluator, not
    # the acceptance test. The two counts below separate the two cases, so a
    # reader can tell a missed defect from an evaluator failure.
    negative_decided = [
        record for record in negative_records if _control_decided(record)
    ]
    negative_flagged = sum(
        record["outcome"] == "rejected"
        if "outcome" in record
        else "behavior_mismatch" in _control_verdicts(record).values()
        for record in negative_decided
    )
    negative_accepted = sum(
        record["outcome"] == "missed"
        if "outcome" in record
        else all(
            verdict == "pass"
            for verdict in _control_verdicts(record).values()
        )
        for record in negative_decided
    )

    invalid = sum(row.get("submission_valid") is not True for row in eligible_rows)
    passed_rows = [row for row in eligible_rows if _official_pass(row)]
    failed_rows = [row for row in eligible_rows if not _official_pass(row)]
    total_tokens = sum(
        _number(row.get("tokens_used"), "run.tokens_used")
        for row in eligible_rows
    )
    pass_tokens = _median(passed_rows, "tokens_used")
    fail_tokens = _median(failed_rows, "tokens_used")
    completed_generations = sum(
        row.get("termination") == "completed" for row in run_rows
    )
    mixed_groups = {
        key
        for key, group in campaign_groups.items()
        if any(_official_pass(row) for row in group)
        and not all(_official_pass(row) for row in group)
    }
    hard_limit_runs = sum(
        row.get("termination") in GENERATION_LIMIT_TERMINATIONS
        for row in run_rows
    )
    if completed_generations + hard_limit_runs != run_count:
        raise ValueError("the generation termination counts do not cover the run set")

    completed_behavior_rows = [
        row
        for row in eligible_rows
        if row.get("submission_valid") is True
        and row.get("evaluator_error") is None
        and all(
            _gate_passes(row, check)
            for check in ("package_build", "execution", "multiple_state")
        )
    ]
    solved_elsewhere_behavior = [
        row
        for row in completed_behavior_rows
        if _group_key(row) in mixed_groups
        and not (
            _gate_passes(row, "required_behavior")
            and _gate_passes(row, "extra_behavior")
        )
    ]
    behavior_both_mismatch = sum(
        not _gate_passes(row, "required_behavior")
        and not _gate_passes(row, "extra_behavior")
        for row in completed_behavior_rows
    )
    behavior_extra_only = sum(
        _gate_passes(row, "required_behavior")
        and not _gate_passes(row, "extra_behavior")
        for row in completed_behavior_rows
    )
    behavior_missing_only = sum(
        not _gate_passes(row, "required_behavior")
        and _gate_passes(row, "extra_behavior")
        for row in completed_behavior_rows
    )
    behavior_verdict_failures = (
        behavior_both_mismatch + behavior_extra_only + behavior_missing_only
    )
    stage_survivors = {
        check: sum(_passes_through(row, index) for row in eligible_rows)
        for index, (check, _) in enumerate(CHECK_ORDER, start=1)
    }
    multiple_state_survivors = stage_survivors["multiple_state"]
    extra_behavior_survivors = stage_survivors["extra_behavior"]
    gates = _behavior_gates(eligible_rows)
    primary_eligible_rows = [
        row
        for row in primary_run_rows
        if row.get("eligible_for_official_score") is not False
    ]
    primary_gates = _behavior_gates(primary_eligible_rows)
    recorded_gates = _mapping(
        _mapping(insights.get("overall"), "insights.overall").get(
            "behavior_gates"
        ),
        "insights.overall.behavior_gates",
    )
    for key, recorded in (
        ("admitted", "admitted_runs"),
        ("required", "required_behavior_passes"),
        ("extra", "extra_behavior_passes"),
        ("equivalence", "trace_equivalence_passes"),
        ("admitted_extra", "admitted_extra_behavior"),
        ("omitted_source", "omitted_source_behavior"),
        ("bidirectional", "bidirectional_behavior_disagreement"),
    ):
        if primary_gates[key] != _integer(
            recorded_gates.get(recorded), f"insights {recorded}"
        ):
            raise ValueError(
                f"the run table and the insight record disagree on {recorded}"
            )
    if gates["equivalence"] != extra_behavior_survivors:
        raise ValueError(
            "the two behavior gates and the check ladder disagree on acceptance"
        )
    if gates["admitted"] != multiple_state_survivors:
        raise ValueError("the prerequisite gates and the check ladder disagree")
    # Both directions can agree on a candidate that a prerequisite gate rejects,
    # because the two gates read different finite configurations.
    equivalent_blocked = (
        sum(
            _gate_passes(row, "required_behavior")
            and _gate_passes(row, "extra_behavior")
            for row in eligible_rows
        )
        - gates["equivalence"]
    )
    expected_bidirectional = (
        (gates["omitted_source"] + gates["bidirectional"])
        * (gates["admitted_extra"] + gates["bidirectional"])
        / gates["admitted"]
    )
    direction_association = phi_coefficient(
        gates["equivalence"],
        gates["admitted_extra"],
        gates["omitted_source"],
        gates["bidirectional"],
    )
    if direction_association is None:
        raise ValueError("the two behavior gates have an empty margin")

    complete_process = sum(row.get("trace_complete") is True for row in process_rows)
    # Group the process rows by how far the run gets, rather than by outcome.
    # The outcome split puts a run that never executed its module in the same
    # group as a run that checked it and still disagreed.
    # A signature names every check the run does not pass, so its first name is
    # the check that rejects the run. These groups carry the process counters
    # only. They leave an evaluator error in its own class, because an
    # infrastructure failure does not describe what the agent did.
    signatures = [str(row.get("failure_signature")) for row in process_rows]
    depth_groups: dict[str, list[dict[str, Any]]] = {
        name: []
        for name in ("invalid", "prerequisite", "behavior", "all_check", "evaluator_error")
    }
    for row, signature in zip(process_rows, signatures):
        if signature == "no_check_reached":
            depth_groups["invalid"].append(row)
        elif signature.startswith(("package_build", "execution", "multiple_state")):
            depth_groups["prerequisite"].append(row)
        elif signature.endswith("behavior"):
            depth_groups["behavior"].append(row)
        elif signature == "passed_every_check":
            depth_groups["all_check"].append(row)
        elif signature == "ineligible":
            depth_groups["evaluator_error"].append(row)
        else:
            raise ValueError(f"unknown process failure signature {signature}")
    prerequisite_rows = depth_groups["prerequisite"]
    process_passed = depth_groups["all_check"]
    process_failed = (
        depth_groups["invalid"]
        + depth_groups["prerequisite"]
        + depth_groups["behavior"]
    )
    scored_process_rows = [
        row
        for row, signature in zip(process_rows, signatures)
        if signature != "ineligible"
    ]
    primary_invalid = sum(
        row.get("submission_valid") is not True for row in primary_eligible_rows
    )
    primary_extra_behavior_survivors = sum(
        _passes_through(row, len(CHECK_ORDER)) for row in primary_eligible_rows
    )
    for name, expected in (
        ("invalid", primary_invalid),
        ("all_check", primary_extra_behavior_survivors),
        ("evaluator_error", primary_evaluator_errors),
    ):
        if len(depth_groups[name]) != expected:
            raise ValueError(f"the process signatures disagree on the {name} runs")
    missing_required_file = sum(
        row.get("submission_error_category") == "missing_required_file"
        for row in process_rows
    )
    invalid_by_model = [
        sum(
            row.get("model") == model and row.get("submission_valid") is not True
            for row in eligible_rows
        )
        for model in MODELS
    ]
    valid_verdict_runs = eligible_count - invalid
    # The first check that rejects each eligible attempt. `stage_survivors` is
    # cumulative, so a difference gives the runs that the next check rejects.
    first_rejections = {
        "package_build": eligible_count - invalid - stage_survivors["package_build"],
        "execution": stage_survivors["package_build"] - stage_survivors["execution"],
        "multiple_state": (
            stage_survivors["execution"] - stage_survivors["multiple_state"]
        ),
    }
    # The failure table claims that every eligible attempt appears once.
    partition = (
        invalid
        + sum(first_rejections.values())
        + gates["admitted_extra"]
        + gates["omitted_source"]
        + gates["bidirectional"]
        + gates["equivalence"]
    )
    if partition != eligible_count:
        raise ValueError("the first-rejection classes do not cover the eligible runs")
    canonical = _feature_group(
        rows=run_rows,
        features=features,
        predicate=lambda feature: feature.get("canonical_example") is True,
        attempts=attempts,
    )
    other = _feature_group(
        rows=run_rows,
        features=features,
        predicate=lambda feature: feature.get("canonical_example") is not True,
        attempts=attempts,
    )
    small = _feature_group(
        rows=run_rows,
        features=features,
        predicate=lambda feature: _integer(
            feature.get("observable_variables"), "observable variables"
        )
        <= 4,
        attempts=attempts,
    )
    large = _feature_group(
        rows=run_rows,
        features=features,
        predicate=lambda feature: _integer(
            feature.get("observable_variables"), "observable variables"
        )
        >= 5,
        attempts=attempts,
    )
    # Source exposure and interface size vary together, so the plain exposure
    # split cannot separate them. These four groups hold interface size fixed
    # and compare the two source groups inside each size band.
    def _matched(*, canonical_source: bool, small_interface: bool) -> dict[str, float | int]:
        return _feature_group(
            rows=run_rows,
            features=features,
            predicate=lambda feature: (
                (feature.get("canonical_example") is True) == canonical_source
                and (
                    _integer(
                        feature.get("observable_variables"),
                        "observable variables",
                    )
                    <= 4
                )
                == small_interface
            ),
            attempts=attempts,
        )

    small_canonical = _matched(canonical_source=True, small_interface=True)
    small_other = _matched(canonical_source=False, small_interface=True)
    large_canonical = _matched(canonical_source=True, small_interface=False)
    large_other = _matched(canonical_source=False, small_interface=False)

    concurrent = _feature_group(
        rows=run_rows,
        features=features,
        predicate=lambda feature: feature.get("domain") == "concurrent",
        attempts=attempts,
    )
    distributed = _feature_group(
        rows=run_rows,
        features=features,
        predicate=lambda feature: feature.get("domain") == "distributed",
        attempts=attempts,
    )

    always_pass, mixed, never_pass = _task_outcome_counts(
        campaign_groups, set(features)
    )
    solved_sets = {
        model: {
            task
            for (group_model, task), group in campaign_groups.items()
            if group_model == model and any(_official_pass(row) for row in group)
        }
        for model in MODELS
    }
    task_multiplicity = Counter(
        sum(task in solved_sets[model] for model in MODELS)
        for task in features
    )
    ever_solved = {
        task for task in features if any(task in solved_sets[model] for model in MODELS)
    }
    never_solved = set(features) - ever_solved

    pairwise_overlap: dict[tuple[str, str], tuple[int, float]] = {}
    for left, right in combinations(MODELS, 2):
        intersection = len(solved_sets[left] & solved_sets[right])
        union = len(solved_sets[left] | solved_sets[right])
        if union == 0:
            raise ValueError(f"the solved sets are empty for {left} and {right}")
        pairwise_overlap[left, right] = (intersection, intersection / union)
    highest_pair = max(pairwise_overlap, key=lambda pair: pairwise_overlap[pair][1])
    lowest_pair = min(pairwise_overlap, key=lambda pair: pairwise_overlap[pair][1])

    def _feature_median(tasks: set[str], name: str) -> float:
        return float(
            median(
                _integer(features[task].get(name), f"task feature {name}")
                for task in tasks
            )
        )

    def _feature_count(
        tasks: set[str], predicate: Callable[[dict[str, Any]], bool]
    ) -> int:
        return sum(predicate(features[task]) for task in tasks)

    ever_canonical = _feature_count(
        ever_solved, lambda feature: feature.get("canonical_example") is True
    )
    never_canonical = _feature_count(
        never_solved, lambda feature: feature.get("canonical_example") is True
    )
    ever_concurrent = _feature_count(
        ever_solved, lambda feature: feature.get("domain") == "concurrent"
    )
    never_concurrent = _feature_count(
        never_solved, lambda feature: feature.get("domain") == "concurrent"
    )

    source_gap = _signed_percentage_gap(
        float(canonical["rate"]), float(other["rate"])
    )
    interface_gap = _signed_percentage_gap(
        float(small["rate"]), float(large["rate"])
    )
    small_exposure_gap = _signed_percentage_gap(
        float(small_canonical["rate"]), float(small_other["rate"])
    )
    large_exposure_gap = _signed_percentage_gap(
        float(large_canonical["rate"]), float(large_other["rate"])
    )
    build_behavior_gap = (
        100
        * (multiple_state_survivors - extra_behavior_survivors)
        / eligible_count
    )
    families = protocol_families(run_rows, tuple(MODELS))
    if sum(family.tasks for family in families) != task_count:
        raise ValueError("the protocol families do not cover the task set")
    leading_model, leading_model_ties = _leading_model(campaign_groups)
    leader_zero = [
        family
        for family in families
        if family.solved_by_model[leading_model] == 0
    ]
    # `protocol_families` sorts by rising rate, so the last one is the best.
    best_family = families[-1]

    # The surface structure of the submitted modules. A group median carries
    # task difficulty, so the paired record is the one that answers whether a
    # measure separates the two outcomes.
    structure_groups = _mapping(structure.get("by_group"), "structure.by_group")
    structure_overall = _mapping(structure.get("overall"), "structure.overall")
    paired = _mapping(structure.get("paired_outcome"), "structure.paired_outcome")
    paired_measures = _mapping(paired.get("measures"), "structure paired measures")
    if (
        _integer(structure.get("run_count"), "structure.run_count")
        != primary_run_count
    ):
        raise ValueError("the structure record does not cover the planned matrix")

    def _group_measure(group: str, measure: str) -> float:
        return _number(
            _mapping(structure_groups.get(group), f"structure group {group}").get(
                measure
            ),
            f"structure {group}.{measure}",
        )

    def _paired_measure(measure: str, field: str) -> float:
        return _number(
            _mapping(
                paired_measures.get(measure), f"structure paired {measure}"
            ).get(field),
            f"structure paired {measure}.{field}",
        )

    lines = [
        "% Generated by `uv run tlaanalysis macros`. Do not edit this file.",
        "\\newif\\ifResultPreview",
        "\\ResultPreviewtrue" if preview else "\\ResultPreviewfalse",
        _macro("CampaignRuns", run_count),
        _macro("EligibleRuns", eligible_count),
        _macro("ScoredSubmissions", eligible_count - invalid),
        _macro("InvalidSubmissions", invalid),
        _macro("EvaluatorErrors", evaluator_errors),
        _macro(
            "GenerationRetries",
            _integer(audit.get("generation_retries"), "generation retries"),
        ),
        _macro(
            "ArchivedSubmissions",
            _integer(audit.get("submissions_archived"), "archived submissions"),
        ),
        _macro("OfficialPasses", passes),
        # The reported result. One attempt group is one agent's k
        # attempts at one task, and it counts as solved when any attempt
        # passes.
        _macro("AttemptsPerTask", attempts),
        # The paper writes pass@\ReportedK, so the printed name follows the
        # campaign instead of stating a k the records may not carry.
        _macro("ReportedK", attempts),
        _macro("PlannedAttemptGroups", len(planned_groups)),
        _macro("AttemptGroups", len(campaign_groups)),
        _macro(
            "GroupsWithEvaluatorErrors",
            sum(
                any(row.get("evaluator_error") is not None for row in group)
                for group in campaign_groups.values()
            ),
        ),
        _macro("SolvedAttemptGroups", solved_groups),
        _macro("TaskCount", task_count),
        _macro("TotalTokens", _format_number(total_tokens)),
        _macro("PassedMedianTokens", _format_number(pass_tokens)),
        _macro("FailedMedianTokens", _format_number(fail_tokens)),
        _macro("FailedPassedTokenRatio", f"{fail_tokens / pass_tokens:.1f}"),
        _macro("CompletedGenerationRuns", completed_generations),
        # An attempt that ends without a generation limit is one where the
        # agent itself decided to submit.
        _macro("FailedRuns", len(failed_rows)),
        # A failure in a group where the same agent also passes the task shows
        # that the prompt lets this agent reach the reference behaviour.
        _macro("MixedOutcomeGroups", len(mixed_groups)),
        _macro(
            "SolvedElsewhereFailures",
            sum(_group_key(row) in mixed_groups for row in failed_rows),
        ),
        _macro(
            "SolvedElsewhereBehaviorFailures",
            len(solved_elsewhere_behavior),
        ),
        _macro(
            "SolvedElsewhereBehaviorSelfStopped",
            sum(
                row.get("termination") == "completed"
                for row in solved_elsewhere_behavior
            ),
        ),
        _macro(
            "SelfStoppedFailures",
            sum(row.get("termination") == "completed" for row in failed_rows),
        ),
        _macro(
            "SelfStoppedBehaviorFailures",
            sum(
                row.get("termination") == "completed"
                and not (
                    _gate_passes(row, "required_behavior")
                    and _gate_passes(row, "extra_behavior")
                )
                for row in completed_behavior_rows
            ),
        ),
        _macro(
            "DiagnosticVariantPassRate",
            _format_rate(
                [row for row in process_rows if row.get("diagnostic_variant_commands", 0) > 0]
            ),
        ),
        _macro(
            "NoDiagnosticVariantPassRate",
            _format_rate(
                [row for row in process_rows if row.get("diagnostic_variant_commands", 0) == 0]
            ),
        ),
        _macro("HardLimitRuns", hard_limit_runs),
        _macro("BehaviorVerdictFailures", behavior_verdict_failures),
        _macro("BehaviorBothMismatch", behavior_both_mismatch),
        _macro("BehaviorExtraOnly", behavior_extra_only),
        _macro("BehaviorMissingOnly", behavior_missing_only),
        _macro("PassedMedianSeconds", _format_number(_median(passed_rows, "duration_seconds"))),
        _macro("FailedMedianSeconds", _format_number(_median(failed_rows, "duration_seconds"))),
        _macro("PassedMedianTlcCalls", _format_number(_median(process_passed, "tlc_calls"))),
        _macro("FailedMedianTlcCalls", _format_number(_median(process_failed, "tlc_calls"))),
        # The same TLC counter, grouped by how far the run gets.
        _macro("PrerequisiteFailureRuns", len(prerequisite_rows)),
        _macro(
            "PrerequisiteMedianTlcCalls",
            _format_median(prerequisite_rows, "tlc_calls"),
        ),
        # The first check that rejects the run, over the planned matrix. These
        # come from the check ladder, so they use the same success rule as every
        # reported rate.
        _macro("BuildFailures", first_rejections["package_build"]),
        _macro("ExecutionFailures", first_rejections["execution"]),
        _macro("MultipleStateFailures", first_rejections["multiple_state"]),
        _macro("BehaviorFailureRuns", len(depth_groups["behavior"])),
        _macro(
            "BehaviorFailureMedianTlcCalls",
            _format_median(depth_groups["behavior"], "tlc_calls"),
        ),
        _macro(
            "AllCheckMedianTlcCalls",
            _format_median(depth_groups["all_check"], "tlc_calls"),
        ),
        # The submission-validity channel: work that never reaches a check.
        _macro("MissingRequiredFileRuns", missing_required_file),
        _macro(
            "InvalidMedianTlcCalls",
            _format_median(depth_groups["invalid"], "tlc_calls"),
        ),
        _macro("MinAgentInvalid", min(invalid_by_model)),
        _macro("MaxAgentInvalid", max(invalid_by_model)),
        _macro("ValidSubmissionRuns", valid_verdict_runs),
        _macro(
            "ValidSubmissionPassRate",
            f"{100 * passes / valid_verdict_runs:.1f}",
        ),
        _macro(
            "EvaluatorErrorMedianTimeouts",
            _format_median(
                depth_groups["evaluator_error"], "tool_timeout_events"
            ),
        ),
        _macro(
            "ScoredMedianTimeouts",
            _format_number(_median(scored_process_rows, "tool_timeout_events")),
        ),
        _macro("CompleteProcessTraces", complete_process),
        _macro(
            "IncompleteProcessTraces", primary_run_count - complete_process
        ),
        # The two behavior gates, measured on one shared input set: the runs
        # that pass the three prerequisite gates. A class name states the
        # direction that fails.
        _macro("BehaviorAgreement", gates["equivalence"]),
        _macro("ExtraBehaviorOnly", gates["admitted_extra"]),
        _macro("RequiredBehaviorOnly", gates["omitted_source"]),
        _macro("BidirectionalMismatch", gates["bidirectional"]),
        _macro(
            "AnyExtraBehavior", gates["admitted_extra"] + gates["bidirectional"]
        ),
        _macro(
            "AnyOmittedBehavior",
            gates["omitted_source"] + gates["bidirectional"],
        ),
        _macro(
            "BehaviorDisagreements", gates["admitted"] - gates["equivalence"]
        ),
        _macro("CompletedBehaviorComparisons", gates["admitted"]),
        _macro("EquivalentBlockedRuns", equivalent_blocked),
        _macro("BehaviorCheckFailures", multiple_state_survivors - extra_behavior_survivors),
        _macro("RequiredGatePasses", gates["required"]),
        _macro("ExtraGatePasses", gates["extra"]),
        _macro("EquivalencePasses", gates["equivalence"]),
        _macro("OneDirectionOnly", gates["admitted_extra"] + gates["omitted_source"]),
        _macro("ExpectedBidirectionalMismatch", f"{expected_bidirectional:.0f}"),
        _macro("DirectionAssociation", f"{direction_association:.2f}"),
        _macro(
            "RequiredGateRate",
            f"{100 * gates['required'] / gates['admitted']:.1f}",
        ),
        _macro(
            "ExtraGateRate",
            f"{100 * gates['extra'] / gates['admitted']:.1f}",
        ),
        _macro(
            "EquivalenceRate",
            f"{100 * gates['equivalence'] / eligible_count:.1f}",
        ),
        _macro("PositiveControlsBuilt", positive_built),
        _macro("PositiveControlsAssessed", positive_assessed),
        _macro("PositiveControlsNoVerdict", positive_built - positive_assessed),
        _macro("PositiveControlsPassed", positive_passed),
        _macro("PositiveControlsUnavailable", task_count - positive_built),
        _macro("PositiveControlsFailed", len(positive_failed_tasks)),
        _macro("PositiveControlsFailedRuns", positive_failed_runs),
        _macro(
            "PositiveControlsFailedPasses",
            sum(
                _official_pass(row)
                for row in run_rows
                if str(row.get("task")) in positive_failed_tasks
            ),
        ),
        _macro(
            "PositiveControlsFailedShare",
            f"{100 * positive_failed_runs / run_count:.1f}",
        ),
        _macro(
            "NegativeControlsDetectedRate",
            f"{100 * negative_detected / len(negative):.1f}",
        ),
        _macro("NegativeControls", len(negative)),
        _macro("NegativeControlsDetected", negative_detected),
        _macro("NegativeControlsDecided", len(negative_decided)),
        _macro("NegativeControlsNoVerdict", len(negative) - len(negative_decided)),
        _macro("NegativeControlsAccepted", negative_accepted),
        _macro("AlwaysPassTasks", always_pass),
        _macro("MixedOutcomeTasks", mixed),
        _macro("NeverPassTasks", never_pass),
        # A task where no attempt of any agent passes G1 has an unresolved
        # interface contract. The paper keeps it apart from modelling failures.
        _macro(
            "NeverBuildTasks",
            len(
                {key[1] for key in campaign_groups}
                - {
                    key[1]
                    for key, group in campaign_groups.items()
                    if any(_passes_through(row, 1) for row in group)
                }
            ),
        ),
        _macro("UnionPassTasks", task_count - never_pass),
        _macro("TasksSolvedByZeroAgents", task_multiplicity[0]),
        _macro("TasksSolvedByOneAgent", task_multiplicity[1]),
        _macro("TasksSolvedByTwoAgents", task_multiplicity[2]),
        _macro("TasksSolvedByThreeAgents", task_multiplicity[3]),
        _macro("TasksSolvedByFourAgents", task_multiplicity[4]),
        _macro("TasksSolvedByFiveAgents", task_multiplicity[5]),
        _macro(
            "MeanAgentsPerSolvedTask",
            f"{sum(len(tasks) for tasks in solved_sets.values()) / len(ever_solved):.2f}",
        ),
        _macro(
            "HighestOverlapPair",
            f"{MODELS[highest_pair[0]]}--{MODELS[highest_pair[1]]}",
        ),
        _macro(
            "HighestOverlapIntersection",
            pairwise_overlap[highest_pair][0],
        ),
        _macro(
            "HighestOverlapJaccard",
            f"{100 * pairwise_overlap[highest_pair][1]:.1f}",
        ),
        _macro(
            "LowestOverlapPair",
            f"{MODELS[lowest_pair[0]]}--{MODELS[lowest_pair[1]]}",
        ),
        _macro("LowestOverlapIntersection", pairwise_overlap[lowest_pair][0]),
        _macro(
            "LowestOverlapJaccard",
            f"{100 * pairwise_overlap[lowest_pair][1]:.1f}",
        ),
        _macro(
            "EverSolvedMedianVariables",
            _format_number(_feature_median(ever_solved, "observable_variables")),
        ),
        _macro(
            "NeverSolvedMedianVariables",
            _format_number(_feature_median(never_solved, "observable_variables")),
        ),
        _macro(
            "EverSolvedMedianActions",
            _format_number(_feature_median(ever_solved, "observable_actions")),
        ),
        _macro(
            "NeverSolvedMedianActions",
            _format_number(_feature_median(never_solved, "observable_actions")),
        ),
        _macro(
            "EverSolvedMedianOperators",
            _format_number(_feature_median(ever_solved, "required_operators")),
        ),
        _macro(
            "NeverSolvedMedianOperators",
            _format_number(_feature_median(never_solved, "required_operators")),
        ),
        _macro(
            "EverSolvedCanonicalTasks",
            ever_canonical,
        ),
        _macro(
            "NeverSolvedCanonicalTasks",
            never_canonical,
        ),
        _macro(
            "EverSolvedCanonicalRate",
            f"{100 * ever_canonical / len(ever_solved):.1f}",
        ),
        _macro(
            "NeverSolvedCanonicalRate",
            f"{100 * never_canonical / len(never_solved):.1f}",
        ),
        _macro(
            "EverSolvedConcurrentTasks",
            ever_concurrent,
        ),
        _macro(
            "NeverSolvedConcurrentTasks",
            never_concurrent,
        ),
        _macro(
            "EverSolvedConcurrentRate",
            f"{100 * ever_concurrent / len(ever_solved):.1f}",
        ),
        _macro(
            "NeverSolvedConcurrentRate",
            f"{100 * never_concurrent / len(never_solved):.1f}",
        ),
        # The protocol families of the task set.
        _macro("ProtocolFamilies", len(families)),
        _macro("BestFamily", best_family.label),
        _macro("BestFamilyTasks", best_family.tasks),
        _macro("BestFamilyRate", f"{best_family.rate_percent:.1f}"),
        _macro(
            "ZeroPassFamilies",
            sum(family.solved_groups == 0 for family in families),
        ),
        _macro("LeaderZeroFamilies", len(leader_zero)),
        _macro("LeaderZeroFamilyTasks", sum(f.tasks for f in leader_zero)),
        _macro("LeaderZeroFamilyRuns", sum(f.attempts for f in leader_zero)),
        _macro("LeadingModel", leading_model),
        _macro("LeadingModelTies", leading_model_ties),
        # The surface structure of the submitted modules.
        _macro(
            "StructureMeasuredRuns",
            _integer(structure.get("measured_runs"), "structure.measured_runs"),
        ),
        _macro(
            "AuxiliaryStateRuns",
            _integer(
                structure_overall.get("runs_with_auxiliary_state"),
                "structure auxiliary state runs",
            ),
        ),
        _macro(
            "InvalidAuxiliaryStateRuns",
            _integer(
                _mapping(
                    structure_groups.get("invalid submission"),
                    "structure invalid group",
                ).get("runs_with_auxiliary_state"),
                "structure invalid auxiliary state runs",
            ),
        ),
        _macro(
            "MissingObservableRuns",
            _integer(
                structure_overall.get("runs_missing_an_observable_variable"),
                "structure missing observable runs",
            ),
        ),
        _macro(
            "AllGateMedianDefinitions",
            _format_number(_group_measure("passes every gate", "definitions")),
        ),
        _macro(
            "BidirectionalMedianDefinitions",
            _format_number(
                _group_measure("both behavior directions", "definitions")
            ),
        ),
        _macro("PairedStructureTasks", _integer(paired.get("tasks"), "paired tasks")),
        _macro(
            "PairedPassDefinitions",
            _format_number(_paired_measure("definitions", "passing_median")),
        ),
        _macro(
            "PairedFailDefinitions",
            _format_number(_paired_measure("definitions", "failing_median")),
        ),
    ]

    for (left, right), (intersection, jaccard) in pairwise_overlap.items():
        prefix = f"{MODELS[left]}{MODELS[right]}"
        lines.extend(
            [
                _macro(f"{prefix}Intersection", intersection),
                _macro(f"{prefix}Jaccard", f"{100 * jaccard:.1f}"),
            ]
        )

    for measure, prefix in (
        ("definitions", "PairedDefinitions"),
        ("action_definitions", "PairedActions"),
        ("next_disjuncts", "PairedDisjuncts"),
    ):
        lines.extend(
            [
                _macro(
                    f"{prefix}FailLarger",
                    _format_number(_paired_measure(measure, "failing_larger")),
                ),
                _macro(
                    f"{prefix}FailSmaller",
                    _format_number(_paired_measure(measure, "failing_smaller")),
                ),
                _macro(
                    f"{prefix}Tied",
                    _format_number(_paired_measure(measure, "tied")),
                ),
            ]
        )

    for index, (check, prefix) in enumerate(CHECK_ORDER[:PREREQUISITE_STAGE], start=1):
        lines.append(_macro(f"{prefix}Survivors", stage_survivors[check]))
    lines.append(
        _macro(
            "MultipleStateRate",
            f"{100 * multiple_state_survivors / eligible_count:.1f}",
        )
    )

    for record, prefix in (
        (canonical, "Canonical"),
        (other, "OtherSource"),
        (small, "SmallInterface"),
        (large, "LargeInterface"),
        (concurrent, "Concurrent"),
        (distributed, "Distributed"),
        (small_canonical, "SmallCanonical"),
        (small_other, "SmallOther"),
        (large_canonical, "LargeCanonical"),
        (large_other, "LargeOther"),
    ):
        lines.extend(
            [
                _macro(f"{prefix}Tasks", record["tasks"]),
                _macro(f"{prefix}Rate", f"{100 * float(record['rate']):.1f}"),
            ]
        )

    lines.extend(
        [
            _macro("SourceExposureGap", f"{source_gap:.1f}"),
            _macro("InterfaceSizeGap", f"{interface_gap:.1f}"),
            _macro("SmallExposureGap", f"{small_exposure_gap:.1f}"),
            _macro("LargeExposureGap", f"{large_exposure_gap:.1f}"),
            _macro("BuildBehaviorGap", f"{build_behavior_gap:.1f}"),
        ]
    )

    for model, prefix in MODELS.items():
        model_rows = [row for row in run_rows if row.get("model") == model]
        eligible_model_rows = [
            row
            for row in model_rows
            if row.get("eligible_for_official_score") is not False
        ]
        model_passes = sum(_official_pass(row) for row in model_rows)
        model_tokens = sum(
            _number(row.get("tokens_used"), f"{model} tokens")
            for row in eligible_model_rows
        )
        # The reported result is pass@k over this agent's planned
        # task groups. Each group holds one task's k attempt identities.
        model_groups = {
            key: group
            for key, group in campaign_groups.items()
            if key[0] == model
        }
        model_task_rates = [
            1.0 if any(_official_pass(row) for row in group) else 0.0
            for group in model_groups.values()
        ]
        model_solved = int(sum(model_task_rates))
        model_stages = {
            check: sum(_passes_through(row, index) for row in eligible_model_rows)
            for index, (check, _) in enumerate(CHECK_ORDER, start=1)
        }
        repeated = repeat[model]
        model_invalid = sum(
            row.get("submission_valid") is not True for row in eligible_model_rows
        )
        model_evaluator_errors = sum(
            row.get("evaluator_error") is not None for row in model_rows
        )
        model_efficiency = 1_000_000 * model_passes / model_tokens
        # Pass@k is one binary outcome for each planned task group, so the
        # interval states how far this sample can settle a reported rate.
        model_interval = wilson_interval(model_solved, len(model_task_rates))
        model_median_tokens = round(_median(eligible_model_rows, "tokens_used"))
        lines.extend(
            [
                _macro(f"{prefix}Runs", len(model_rows)),
                _macro(f"{prefix}Passes", model_passes),
                _macro(f"{prefix}Solved", model_solved),
                _macro(f"{prefix}Tasks", len(model_task_rates)),
                _macro(
                    f"{prefix}PassAtK",
                    f"{100 * model_solved / len(model_task_rates):.1f}",
                ),
                # Every group holds k attempts, so the pass share of all
                # planned attempts is the unbiased pass@1 estimate.
                _macro(
                    f"{prefix}PassAtOne",
                    f"{100 * model_passes / len(model_rows):.1f}",
                ),
                _macro(f"{prefix}PassAtKLow", f"{100 * model_interval[0]:.1f}"),
                _macro(f"{prefix}PassAtKHigh", f"{100 * model_interval[1]:.1f}"),
                _macro(f"{prefix}Efficiency", f"{model_efficiency:.2f}"),
                _macro(f"{prefix}Invalid", model_invalid),
                _macro(f"{prefix}EvaluatorErrors", model_evaluator_errors),
                _macro(f"{prefix}ZeroPassGroups", repeated.multiplicity[0]),
                _macro(f"{prefix}OnePassGroups", repeated.multiplicity[1]),
                _macro(f"{prefix}TwoPassGroups", repeated.multiplicity[2]),
                _macro(f"{prefix}ThreePassGroups", repeated.multiplicity[3]),
                _macro(f"{prefix}StableZeroPassGroups", repeated.stable_zero_pass),
                _macro(f"{prefix}MedianTokens", f"{model_median_tokens:,}"),
            ]
        )
        for check, check_prefix in CHECK_ORDER[:PREREQUISITE_STAGE]:
            lines.append(
                _macro(f"{prefix}{check_prefix}Survivors", model_stages[check])
            )

        model_gates = _behavior_gates(eligible_model_rows)
        lines.extend(
            [
                _macro(f"{prefix}RequiredGatePasses", model_gates["required"]),
                _macro(f"{prefix}ExtraGatePasses", model_gates["extra"]),
                _macro(
                    f"{prefix}EquivalencePasses", model_gates["equivalence"]
                ),
            ]
        )
        if model_passes != model_stages["extra_behavior"]:
            raise ValueError(
                f"the semantic pass count and five-check survival disagree for {model}"
            )

    # Each comparison pools the attempts of each side for every task, then
    # applies a sign test over the tasks where the two sides differ.
    for name, first, second in AGENT_COMPARISONS:
        def side_rate(models: tuple[str, ...], task: str) -> float:
            groups = [campaign_groups[(model, task)] for model in models]
            return sum(
                _official_pass(row) for group in groups for row in group
            ) / sum(len(group) for group in groups)

        tasks = sorted({task for _, task in campaign_groups})
        first_rates = {task: side_rate(first, task) for task in tasks}
        second_rates = {task: side_rate(second, task) for task in tasks}
        wins = sum(first_rates[task] > second_rates[task] for task in tasks)
        losses = sum(first_rates[task] < second_rates[task] for task in tasks)
        lines.extend(
            [
                _macro(f"{name}Wins", wins),
                _macro(f"{name}Losses", losses),
                _macro(f"{name}SignP", _format_p(sign_test(wins, losses))),
                _macro(
                    f"{name}FirstPassAtOne",
                    f"{100 * sum(first_rates.values()) / len(tasks):.1f}",
                ),
                _macro(
                    f"{name}SecondPassAtOne",
                    f"{100 * sum(second_rates.values()) / len(tasks):.1f}",
                ),
                _macro(
                    f"{name}OnlyFirst",
                    sum(first_rates[t] > 0 and second_rates[t] == 0 for t in tasks),
                ),
                _macro(
                    f"{name}OnlySecond",
                    sum(first_rates[t] == 0 and second_rates[t] > 0 for t in tasks),
                ),
            ]
        )


    for passes in range(4):
        lines.append(
            _macro(
                ("Zero", "One", "Two", "Three")[passes] + "PassGroups",
                sum(record.multiplicity[passes] for record in repeat.values()),
            )
        )
    lines.append(
        _macro(
            "StableZeroPassGroups",
            sum(record.stable_zero_pass for record in repeat.values()),
        )
    )

    lines.extend(_confirmation_macros(confirmation))
    if encoding_audit is not None:
        lines.extend(_encoding_macros(encoding_audit))

    return "\n".join(lines) + "\n"
