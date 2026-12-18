"""Cross-check the public artifacts of one clean evaluation."""

from __future__ import annotations

import base64
import json
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path, PurePosixPath
from typing import Any

from ..evaluator import Check
from ..executor import AgentLimits, accounting_budget_compliant
from .insights import analyze_agent_behavior
from .process import (
    FEATURE_NAMES,
    PROCESS_RECORD_KEYS,
    aggregate_process_records,
)
from .retries import RETRY_RECORD_KEYS
from .submissions import (
    MAX_ARCHIVED_SUBMISSION_BYTES,
    MAX_ARCHIVED_SUBMISSION_FILES,
    PRIVATE_TEXT_PATTERN,
    submission_evidence_digest,
    submission_files_digest,
)


CHECKS = {check.value for check in Check}
PUBLIC_RUN_KEYS = {
    "agent",
    "budget_compliant",
    "category",
    "checks",
    "cli_version",
    "cohort",
    "difficulty",
    "domain",
    "duration_seconds",
    "eligible_for_official_score",
    "evaluator_error",
    "evaluator_image",
    "evaluator_version",
    "has_liveness",
    "limits",
    "model",
    "official_pass",
    "reasoning_effort",
    "seed",
    "submission_digest",
    "submission_error",
    "submission_valid",
    "task",
    "task_digest",
    "termination",
    "token_enforcement",
    "tokens_used",
    "tool_calls",
}
PRIVATE_TEXT = re.compile(PRIVATE_TEXT_PATTERN, re.IGNORECASE)
SUBMISSION_RECORD_KEYS = {
    "agent",
    "model",
    "task",
    "seed",
    "submission_digest",
    "archive_digest",
    "files",
    "binary_files",
    "omitted_file_digests",
    "evidence_digest",
}
GENERATION_RECORD_REQUIRED_KEYS = {
    "agent",
    "model",
    "task",
    "seed",
    "termination",
    "exit_code",
    "agent_completed",
    "usage_verified",
    "tokens_used",
    "tool_calls",
    "duration_seconds",
    "budget_compliant",
    "submission_valid",
    "eligible_for_official_score",
    "submission_error",
}
GENERATION_RECORD_OPTIONAL_KEYS = {
    "started_at",
    "finished_at",
    "reasoning_effort",
    "token_enforcement",
    "cli_version",
    "limits",
    "sandbox_profile",
    "category",
    "difficulty",
    "domain",
    "has_liveness",
}
RETRY_CATEGORIES = {
    "missing_terminal_record",
    "noneligible_generation",
    "provider_or_cli_error",
}


def _audit_generation_checkpoint(
    payload: dict[str, Any],
    expected: set[tuple[str, str, str, int]],
    runs: list[dict[str, Any]],
) -> int:
    if payload.get("schema_version") != "1.0":
        raise ValueError("generation checkpoint has an unsupported schema")
    if payload.get("kind") != "clean_evaluation_generation_checkpoint":
        raise ValueError("generation checkpoint has an unsupported kind")
    records = [
        _mapping(item, "generation checkpoint record")
        for item in _list(payload.get("records"), "generation checkpoint records")
    ]
    if payload.get("run_count") != len(records) or len(records) != len(
        expected
    ):
        raise ValueError("generation checkpoint count does not match")
    if payload.get("eligible_run_count") != len(records):
        raise ValueError("generation checkpoint contains an ineligible run")

    public_by_identity = {
        (
            str(run["agent"]),
            str(run["model"]),
            str(run["task"]),
            int(run["seed"]),
        ): run
        for run in runs
    }
    identities: list[tuple[str, str, str, int]] = []
    for record in records:
        keys = set(record)
        if not GENERATION_RECORD_REQUIRED_KEYS <= keys or (
            keys
            - GENERATION_RECORD_REQUIRED_KEYS
            - GENERATION_RECORD_OPTIONAL_KEYS
        ):
            raise ValueError(
                "generation checkpoint record has unexpected fields"
            )
        identity = (
            str(record.get("agent")),
            str(record.get("model")),
            str(record.get("task")),
            int(record.get("seed") or 0),
        )
        identities.append(identity)
        public_run = public_by_identity.get(identity)
        if public_run is None:
            continue
        for checkpoint_name, public_name in (
            ("termination", "termination"),
            ("tokens_used", "tokens_used"),
            ("tool_calls", "tool_calls"),
            ("duration_seconds", "duration_seconds"),
            ("budget_compliant", "budget_compliant"),
            ("submission_valid", "submission_valid"),
            ("submission_error", "submission_error"),
            ("reasoning_effort", "reasoning_effort"),
            ("token_enforcement", "token_enforcement"),
            ("cli_version", "cli_version"),
            ("limits", "limits"),
            ("category", "category"),
            ("difficulty", "difficulty"),
            ("domain", "domain"),
            ("has_liveness", "has_liveness"),
        ):
            if (
                checkpoint_name in record
                and record[checkpoint_name] != public_run.get(public_name)
            ):
                raise ValueError(
                    "generation checkpoint does not match public runs"
                )
        if record.get("eligible_for_official_score") is not True:
            raise ValueError("generation checkpoint record is not eligible")
        if record.get("submission_error") not in {
            None,
            "submission validation error",
        }:
            raise ValueError(
                "generation checkpoint submission error is not redacted"
            )
        for name in ("tokens_used", "tool_calls", "duration_seconds"):
            value = record.get(name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or value < 0
            ):
                raise ValueError(
                    f"generation checkpoint has invalid {name}"
                )
        if PRIVATE_TEXT.search(json.dumps(record, sort_keys=True)):
            raise ValueError(
                "generation checkpoint contains private-looking text"
            )
    if len(set(identities)) != len(records):
        raise ValueError("generation checkpoint identities are not unique")
    if set(identities) != expected:
        raise ValueError(
            "generation checkpoint identities do not match the plan"
        )
    if identities != sorted(identities):
        raise ValueError(
            "generation checkpoint records are not in deterministic order"
        )
    return len(records)


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _digest(path: Path) -> str:
    return f"sha256:{sha256(path.read_bytes()).hexdigest()}"


def _mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def _list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    return value


def _planned_identities(
    plan: dict[str, Any], tasks: list[str]
) -> set[tuple[str, str, str, int]]:
    configurations = _list(plan.get("configurations"), "plan configurations")
    seeds = _list(plan.get("seeds"), "plan seeds")
    identities: set[tuple[str, str, str, int]] = set()
    for configuration_value in configurations:
        configuration = _mapping(
            configuration_value, "plan configuration"
        )
        for task in tasks:
            for seed in seeds:
                identities.add(
                    (
                        str(configuration.get("agent")),
                        str(configuration.get("model")),
                        task,
                        int(seed),
                    )
                )
    return identities


def _audit_runs(
    payload: dict[str, Any],
    expected: set[tuple[str, str, str, int]],
    expected_evaluator_images: set[str],
) -> tuple[list[dict[str, Any]], int, dict[str, str]]:
    runs = [
        _mapping(item, "public run")
        for item in _list(payload.get("runs"), "public runs")
    ]
    if payload.get("run_count") != len(runs):
        raise ValueError("public run_count does not match the runs list")
    identities = {
        (
            str(run.get("agent")),
            str(run.get("model")),
            str(run.get("task")),
            int(run.get("seed") or 0),
        )
        for run in runs
    }
    if len(identities) != len(runs):
        raise ValueError("public run identities are not unique")
    if identities != expected:
        raise ValueError("public run identities do not match the plan")

    reached_score = 0
    task_digests: dict[str, set[str]] = defaultdict(set)
    for run in runs:
        unexpected = set(run) - PUBLIC_RUN_KEYS
        if unexpected:
            raise ValueError(
                f"public run has unexpected fields: {sorted(unexpected)}"
            )
        eligible = run.get("eligible_for_official_score") is True
        evaluator_error = run.get("evaluator_error")
        if eligible and evaluator_error is not None:
            raise ValueError("eligible public run has an evaluator error")
        if not eligible and evaluator_error != "evaluator infrastructure error":
            raise ValueError(
                "public run exclusion is not an evaluator infrastructure error"
            )
        if not eligible and run.get("official_pass") is not None:
            raise ValueError("excluded public run has an official verdict")
        if run.get("evaluator_image") not in expected_evaluator_images:
            raise ValueError("public run does not pin the evaluator image")
        try:
            expected_budget_compliant = accounting_budget_compliant(
                duration_seconds=float(run["duration_seconds"]),
                tokens_used=int(run["tokens_used"]),
                tool_calls=int(run["tool_calls"]),
                termination_reason=str(run["termination"]),
                limits=AgentLimits.model_validate(run["limits"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("public run has invalid budget fields") from exc
        if run.get("budget_compliant") is not expected_budget_compliant:
            raise ValueError(
                "public run budget compliance does not match recorded usage"
            )
        if not expected_budget_compliant and run.get("official_pass") is True:
            raise ValueError("budget-noncompliant public run claims a pass")
        submission_error = run.get("submission_error")
        if submission_error not in {None, "submission validation error"}:
            raise ValueError("public submission error is not redacted")
        checks = _mapping(run.get("checks"), "public run checks")
        if submission_error:
            if checks:
                raise ValueError("submission-invalid run has check results")
        elif checks or eligible:
            if set(checks) != CHECKS:
                raise ValueError("scored run does not contain all public checks")
            if set(checks.values()) - {"pass", "fail"}:
                raise ValueError("public check has an unsupported verdict")
            if eligible:
                reached_score += 1
            for name in (
                "task_digest",
                "submission_digest",
                "evaluator_version",
            ):
                value = run.get(name)
                if not isinstance(value, str) or not value:
                    raise ValueError(f"scored run has no {name}")
            digest = str(run["task_digest"])
            task_digests[str(run["task"])].add(digest)
        if PRIVATE_TEXT.search(json.dumps(run, sort_keys=True)):
            raise ValueError("public run contains private-looking text")
    if any(len(values) != 1 for values in task_digests.values()):
        raise ValueError("scored runs pin conflicting task digests")
    return (
        runs,
        reached_score,
        {
            task: next(iter(values))
            for task, values in sorted(task_digests.items())
        },
    )


def _audit_scoring_smoke(
    plan: dict[str, Any],
    runs: list[dict[str, Any]],
    expected_evaluator_images: set[str],
) -> None:
    smoke = _mapping(
        plan.get("docker_scoring_smoke"), "Docker scoring smoke"
    )
    identity = (
        str(smoke.get("agent")),
        str(smoke.get("model")),
        str(smoke.get("task")),
        int(smoke.get("seed") or 0),
    )
    matches = [
        run
        for run in runs
        if (
            str(run.get("agent")),
            str(run.get("model")),
            str(run.get("task")),
            int(run.get("seed") or 0),
        )
        == identity
    ]
    if len(matches) != 1:
        raise ValueError("Docker scoring smoke identity does not match a run")
    run = matches[0]
    if (
        smoke.get("all_five_checks") != "pass"
        or run.get("official_pass") is not True
        or set(_mapping(run.get("checks"), "smoke run checks").values())
        != {"pass"}
        or smoke.get("evaluator_image") not in expected_evaluator_images
        or run.get("evaluator_image") != smoke.get("evaluator_image")
        or any(
            smoke.get(name) != run.get(name)
            for name in (
                "evaluator_version",
                "task_digest",
                "submission_digest",
            )
        )
    ):
        raise ValueError("Docker scoring smoke does not match its public run")


def _evaluator_sources(plan: dict[str, Any]) -> dict[str, str]:
    """Read each approved evaluator image and source binding."""

    image = plan.get("validated_evaluator_image")
    commit = plan.get("evaluator_source_commit")
    if not isinstance(image, str) or "@sha256:" not in image:
        raise ValueError("plan does not pin a validated evaluator image")
    if (
        not isinstance(commit, str)
        or re.fullmatch(r"[0-9a-f]{40}", commit) is None
    ):
        raise ValueError("plan does not pin the evaluator source commit")
    sources = {image: commit}
    compatible = _list(
        plan.get("compatible_evaluator_images", []),
        "compatible evaluator images",
    )
    for value in compatible:
        record = _mapping(value, "compatible evaluator image")
        if set(record) != {"evaluator_image", "evaluator_source_commit"}:
            raise ValueError("compatible evaluator image has unexpected fields")
        compatible_image = record.get("evaluator_image")
        compatible_commit = record.get("evaluator_source_commit")
        if (
            not isinstance(compatible_image, str)
            or "@sha256:" not in compatible_image
            or not isinstance(compatible_commit, str)
            or re.fullmatch(r"[0-9a-f]{40}", compatible_commit) is None
            or compatible_image in sources
        ):
            raise ValueError("compatible evaluator image binding is invalid")
        sources[compatible_image] = compatible_commit
    return sources


def _audit_summary(
    summary: dict[str, Any],
    runs: list[dict[str, Any]],
    reached_score: int,
    model_counts: Counter[str],
) -> None:
    eligible_runs = [
        run for run in runs if run.get("eligible_for_official_score") is True
    ]
    passed = sum(run.get("official_pass") is True for run in eligible_runs)
    if summary.get("generated_runs") != len(runs):
        raise ValueError("summary generated_runs does not match public runs")
    if summary.get("eligible_runs") != len(eligible_runs):
        raise ValueError("summary eligible_runs does not match public runs")
    if summary.get("runs_that_reached_a_score") != reached_score:
        raise ValueError("summary scored count does not match public runs")
    overall = _mapping(summary.get("overall"), "summary overall")
    if (
        overall.get("eligible") != len(eligible_runs)
        or overall.get("passed") != passed
    ):
        raise ValueError("summary overall counts do not match public runs")
    by_agent = _mapping(summary.get("by_agent"), "summary by_agent")
    if set(by_agent) != set(model_counts):
        raise ValueError("summary model set does not match the plan")
    for model, expected_count in model_counts.items():
        record = _mapping(by_agent.get(model), "summary model")
        eligible_count = sum(
            run.get("eligible_for_official_score") is True
            and str(run["model"]) == model
            for run in runs
        )
        if record.get("eligible") != eligible_count:
            raise ValueError(f"summary count does not match for {model}")
        measure = record.get("pass_at_k")
        if not isinstance(measure, dict):
            raise ValueError(f"summary has no pass@k record for {model}")
        interval = measure.get("task_cluster_95_ci")
        if not isinstance(interval, list) or len(interval) != 2:
            raise ValueError(
                f"summary has no task-clustered interval for {model}"
            )
    task_counts = Counter(str(run["task"]) for run in eligible_runs)
    by_task = _mapping(summary.get("by_task"), "summary by_task")
    if set(by_task) != set(task_counts):
        raise ValueError("summary task set does not match the plan")
    for task, expected_count in task_counts.items():
        record = _mapping(by_task.get(task), "summary task")
        if record.get("eligible") != expected_count:
            raise ValueError(f"summary count does not match for {task}")


def _audit_findings(
    findings: dict[str, Any],
    *,
    runs: list[dict[str, Any]],
    run_count: int,
    tasks: list[str],
    model_counts: Counter[str],
    expected_attempts: int,
) -> None:
    eligible_runs = [
        run for run in runs if run.get("eligible_for_official_score") is True
    ]
    eligible_count = len(eligible_runs)
    if findings.get("eligible_runs") != eligible_count:
        raise ValueError("findings run count does not match")
    if findings.get("planned_runs", run_count) != run_count:
        raise ValueError("findings planned count does not match")
    if findings.get(
        "evaluator_infrastructure_errors", run_count - eligible_count
    ) != (run_count - eligible_count):
        raise ValueError("findings exclusion count does not match")
    task_count = len(tasks)
    model_count = len(model_counts)
    if findings.get("task_count") != task_count:
        raise ValueError("findings task count does not match")
    task_features = [
        _mapping(item, "findings task feature")
        for item in _list(findings.get("task_features"), "findings task features")
    ]
    feature_tasks = [str(item.get("task_id")) for item in task_features]
    if len(feature_tasks) != len(set(feature_tasks)) or set(feature_tasks) != set(
        tasks
    ):
        raise ValueError("findings task features do not match the task set")
    noncanonical_tasks = {
        str(item["task_id"])
        for item in task_features
        if item.get("canonical_example") is False
    }
    if any(
        not isinstance(item.get("canonical_example"), bool)
        for item in task_features
    ):
        raise ValueError("findings source classes must be Boolean")

    def effectiveness_efficiency(
        rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            by_task[str(row["task"])].append(row)
        passed = sum(row.get("official_pass") is True for row in rows)
        tokens = [
            float(row["tokens_used"])
            for row in rows
            if isinstance(row.get("tokens_used"), (int, float))
            and not isinstance(row.get("tokens_used"), bool)
        ]
        total_tokens = sum(tokens) if len(tokens) == len(rows) else None
        return {
            "tasks": len(by_task),
            "passed": passed,
            "eligible": len(rows),
            # One configuration and one task make one attempt group, and the
            # group counts as solved when any attempt passes.
            "pass_at_k": (
                sum(
                    any(item.get("official_pass") is True for item in values)
                    for values in by_task.values()
                )
                / len(by_task)
                if by_task
                else None
            ),
            "recorded_token_runs": len(tokens),
            "total_tokens": total_tokens,
            "successful_runs_per_million_tokens": (
                1_000_000 * passed / total_tokens if total_tokens else None
            ),
        }

    noncanonical_runs = [
        run
        for run in eligible_runs
        if str(run["task"]) in noncanonical_tasks
    ]
    expected_primary = {
        "overall": effectiveness_efficiency(noncanonical_runs),
        "by_model": {
            model: effectiveness_efficiency(
                [
                    run
                    for run in noncanonical_runs
                    if str(run["model"]) == model
                ]
            )
            for model in sorted(model_counts)
        },
    }
    if (
        findings.get("primary_noncanonical_effectiveness_efficiency")
        != expected_primary
    ):
        raise ValueError(
            "findings primary effectiveness and efficiency do not match runs"
        )
    expected_all_tasks = {
        "overall": effectiveness_efficiency(eligible_runs),
        "by_model": {
            model: effectiveness_efficiency(
                [
                    run
                    for run in eligible_runs
                    if str(run["model"]) == model
                ]
            )
            for model in sorted(model_counts)
        },
    }
    if findings.get("all_task_effectiveness_efficiency") != expected_all_tasks:
        raise ValueError(
            "findings all-task effectiveness and efficiency do not match runs"
        )
    stability = _mapping(
        findings.get("repeated_run_stability"), "repeat stability"
    )
    expected_pairs = task_count * model_count
    eligible_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(
        list
    )
    for run in eligible_runs:
        eligible_groups[(str(run["model"]), str(run["task"]))].append(run)
    complete_groups = sum(
        len(values) == expected_attempts
        and len({int(item["seed"]) for item in values}) == expected_attempts
        for values in eligible_groups.values()
    )
    if (
        stability.get("expected_attempts") != expected_attempts
        or stability.get("model_task_pairs", expected_pairs) != expected_pairs
        or stability.get("complete_model_task_pairs") != complete_groups
        or stability.get("incomplete_model_task_pairs")
        != expected_pairs - complete_groups
    ):
        raise ValueError("findings do not contain complete attempt groups")
    by_model = _mapping(
        findings.get("repeated_run_stability_by_model"),
        "repeat stability by model",
    )
    if len(by_model) != model_count:
        raise ValueError("findings repeat model set does not match")
    for model, model_value in by_model.items():
        record = _mapping(model_value, "model repeat stability")
        model_complete = sum(
            len(values) == expected_attempts
            and len({int(item["seed"]) for item in values})
            == expected_attempts
            for (group_model, _), values in eligible_groups.items()
            if group_model == model
        )
        if (
            record.get("model_task_pairs", task_count) != task_count
            or record.get("complete_model_task_pairs") != model_complete
            or record.get("incomplete_model_task_pairs")
            != task_count - model_complete
        ):
            raise ValueError("findings model attempt groups do not match")

    signatures = _mapping(
        findings.get("failure_signatures"), "findings failure signatures"
    )
    if sum(int(value) for value in signatures.values()) != eligible_count:
        raise ValueError("findings failure signatures do not cover all runs")
    signatures_by_model = _mapping(
        findings.get("failure_signatures_by_model"),
        "findings failure signatures by model",
    )
    if set(signatures_by_model) != set(model_counts):
        raise ValueError("findings failure-signature model set does not match")
    for model in model_counts:
        values = _mapping(
            signatures_by_model[model], "model failure signatures"
        )
        expected_count = sum(
            str(run["model"]) == model for run in eligible_runs
        )
        if sum(int(value) for value in values.values()) != expected_count:
            raise ValueError(
                f"findings failure signatures do not cover {model}"
            )

    task_outcomes = _mapping(
        findings.get("task_outcomes"), "findings task outcomes"
    )
    if set(task_outcomes) != set(tasks):
        raise ValueError("findings task-outcome set does not match")
    for task, task_value in task_outcomes.items():
        task_record = _mapping(task_value, "task outcome")
        task_eligible = [
            run for run in eligible_runs if str(run["task"]) == task
        ]
        if task_record.get("eligible") != len(task_eligible):
            raise ValueError(f"findings task count does not match for {task}")
        task_signatures = _mapping(
            task_record.get("failure_signatures"), "task failure signatures"
        )
        if (
            sum(int(value) for value in task_signatures.values())
            != len(task_eligible)
        ):
            raise ValueError(
                f"findings failure signatures do not cover task {task}"
            )
        task_by_model = _mapping(
            task_record.get("by_model"), "task outcomes by model"
        )
        if set(task_by_model) != set(model_counts):
            raise ValueError(
                f"findings task model set does not match for {task}"
            )
        for model, model_value in task_by_model.items():
            model_record = _mapping(model_value, "task model outcome")
            model_eligible = sum(
                str(run["model"]) == model for run in task_eligible
            )
            if model_record.get("eligible") != model_eligible:
                raise ValueError(
                    "findings task attempt group does not match for "
                    f"{task}/{model}"
                )
            model_signatures = _mapping(
                model_record.get("failure_signatures"),
                "task model failure signatures",
            )
            if (
                sum(int(value) for value in model_signatures.values())
                != model_eligible
            ):
                raise ValueError(
                    "findings failure signatures do not cover "
                    f"{task}/{model}"
                )


def _audit_process(
    process: dict[str, Any],
    runs: list[dict[str, Any]],
    expected: set[tuple[str, str, str, int]],
    model_counts: Counter[str],
) -> tuple[int, int]:
    if process.get("schema_version") != "1.3":
        raise ValueError("process evidence has an unsupported schema version")
    if process.get("kind") != "privacy_safe_agent_process_evidence":
        raise ValueError("process evidence has an unsupported kind")
    records = [
        _mapping(item, "process run record")
        for item in _list(process.get("run_records"), "process run records")
    ]
    if len(records) != len(expected):
        raise ValueError("process run count does not match")
    public_by_identity = {
        (
            str(run["agent"]),
            str(run["model"]),
            str(run["task"]),
            int(run["seed"]),
        ): run
        for run in runs
    }
    identities: list[tuple[str, str, str, int]] = []
    for record in records:
        if set(record) != PROCESS_RECORD_KEYS:
            raise ValueError("process run record has unexpected fields")
        identity = (
            str(record.get("agent")),
            str(record.get("model")),
            str(record.get("task")),
            int(record.get("seed") or 0),
        )
        identities.append(identity)
        if record.get("submission_valid") not in {True, False}:
            raise ValueError("process submission_valid is not Boolean")
        category = record.get("submission_error_category")
        if category not in {
            None,
            "undeclared_files",
            "unsupported_files",
            "missing_required_file",
            "unsafe_symlink",
            "size_limit",
            "other_validation_error",
        }:
            raise ValueError("process submission error category is invalid")
        for name in FEATURE_NAMES:
            value = record.get(name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"process feature is invalid: {name}")
        trace_complete = record.get("trace_complete")
        if not isinstance(trace_complete, bool):
            raise ValueError("process trace_complete is not Boolean")
        if trace_complete is not (record.get("trace_parse_errors") == 0):
            raise ValueError(
                "process trace_complete does not match trace parse errors"
            )
        public_run = public_by_identity.get(identity)
        if public_run is None:
            continue
        if public_run.get("eligible_for_official_score") is not True:
            expected_signature = "ineligible"
            expected_outcome = "ineligible"
        else:
            public_checks = _mapping(
                public_run.get("checks"), "public process checks"
            )
            failed_checks = [
                check.value
                for check in Check
                if public_checks.get(check.value) == "fail"
            ]
            expected_signature = (
                "no_check_reached"
                if public_run.get("submission_error")
                else "__".join(failed_checks) or "passed_every_check"
            )
            expected_outcome = (
                "passed"
                if public_run.get("official_pass") is True
                else "failed"
            )
        if (
            record.get("submission_valid")
            is not public_run.get("submission_valid")
            or record.get("outcome") != expected_outcome
            or record.get("failure_signature") != expected_signature
        ):
            raise ValueError("process run outcome does not match public runs")
    if len(set(identities)) != len(records):
        raise ValueError("process run identities are not unique")
    if set(identities) != expected:
        raise ValueError("process run identities do not match the plan")
    expected_order = sorted(identities)
    if identities != expected_order:
        raise ValueError("process run records are not in deterministic order")

    overall = _mapping(process.get("overall"), "process overall")
    if overall.get("runs") != len(records):
        raise ValueError("process run count does not match")
    parse_errors = _mapping(
        overall.get("trace_parse_errors"), "process trace_parse_errors"
    )
    parse_error_total = sum(
        int(record["trace_parse_errors"]) for record in records
    )
    if parse_errors.get("total") != parse_error_total:
        raise ValueError("process trace parse error total does not match")
    outcomes = _mapping(process.get("by_outcome"), "process outcomes")
    if (
        "pending_score" in outcomes
        and _mapping(outcomes["pending_score"], "process outcome").get(
            "runs", 0
        )
    ):
        raise ValueError("process aggregate contains unsettled runs")
    by_model = _mapping(process.get("by_model"), "process by_model")
    if set(by_model) != set(model_counts):
        raise ValueError("process model set does not match the plan")
    for model, expected_count in model_counts.items():
        record = _mapping(by_model.get(model), "process model")
        if record.get("runs") != expected_count:
            raise ValueError(f"process count does not match for {model}")
    expected_aggregates = aggregate_process_records(records)
    for name, expected_value in expected_aggregates.items():
        if process.get(name) != expected_value:
            raise ValueError(f"process aggregate does not match: {name}")
    if PRIVATE_TEXT.search(json.dumps(process, sort_keys=True)):
        raise ValueError("process evidence contains private-looking text")
    complete_trace_count = sum(
        record["trace_complete"] is True for record in records
    )
    return parse_error_total, complete_trace_count


def _audit_submissions(
    payload: dict[str, Any],
    expected: set[tuple[str, str, str, int]],
    runs: list[dict[str, Any]],
) -> int:
    if payload.get("kind") != "clean_evaluation_agent_submissions":
        raise ValueError("submission evidence has an unsupported kind")
    schema_version = payload.get("schema_version")
    if schema_version not in {"1.0", "1.1", "1.2"}:
        raise ValueError("submission evidence has an unsupported schema")
    requires_binding_digest = schema_version == "1.2"
    records = [
        _mapping(item, "submission record")
        for item in _list(payload.get("records"), "submission records")
    ]
    if payload.get("run_count") != len(records) or len(records) != len(
        expected
    ):
        raise ValueError("submission record count does not match")
    public_by_identity = {
        (
            str(run["agent"]),
            str(run["model"]),
            str(run["task"]),
            int(run["seed"]),
        ): run
        for run in runs
    }
    identities: list[tuple[str, str, str, int]] = []
    for record in records:
        if (
            set(record) - SUBMISSION_RECORD_KEYS
            or (
                SUBMISSION_RECORD_KEYS
                - {
                    "binary_files",
                    "archive_digest",
                    "omitted_file_digests",
                    "evidence_digest",
                }
            )
            - set(record)
        ):
            raise ValueError("submission record has unexpected fields")
        identity = (
            str(record.get("agent")),
            str(record.get("model")),
            str(record.get("task")),
            int(record.get("seed") or 0),
        )
        identities.append(identity)
        files = _mapping(record.get("files"), "submission files")
        binary_files = _mapping(
            record.get("binary_files", {}), "binary submission files"
        )
        omitted_files = _mapping(
            record.get("omitted_file_digests", {}),
            "omitted submission files",
        )
        if set(files) & set(binary_files):
            raise ValueError("submission file appears as text and binary")
        if (set(files) | set(binary_files)) & set(omitted_files):
            raise ValueError("submission file appears as archived and omitted")
        for name, digest_value in omitted_files.items():
            path = PurePosixPath(name)
            if (
                not name
                or "\\" in name
                or path.is_absolute()
                or any(part in {"", ".", ".."} for part in path.parts)
            ):
                raise ValueError("submission evidence has an unsafe file path")
            if not isinstance(digest_value, str) or not re.fullmatch(
                r"[0-9a-f]{64}", digest_value
            ):
                raise ValueError("omitted submission file digest is invalid")
        if (
            len(files) + len(binary_files) + len(omitted_files)
            > MAX_ARCHIVED_SUBMISSION_FILES
        ):
            raise ValueError("submission evidence contains too many files")
        byte_count = 0
        for name, value in [*files.items(), *binary_files.items()]:
            path = PurePosixPath(name)
            if (
                not name
                or "\\" in name
                or path.is_absolute()
                or any(part in {"", ".", ".."} for part in path.parts)
            ):
                raise ValueError("submission evidence has an unsafe file path")
            if not isinstance(value, str):
                raise ValueError("submission evidence file data is not text")
            if name in files:
                byte_count += len(value.encode())
            else:
                try:
                    decoded = base64.b64decode(value, validate=True)
                except ValueError as exc:
                    raise ValueError(
                        "submission evidence has invalid base64"
                    ) from exc
                byte_count += len(decoded)
                if PRIVATE_TEXT.search(decoded.decode("utf-8", errors="ignore")):
                    raise ValueError(
                        "submission evidence contains private-looking text"
                    )
        if byte_count > MAX_ARCHIVED_SUBMISSION_BYTES:
            raise ValueError("submission evidence exceeds 5 MB")
        digest = submission_files_digest(files, binary_files)
        archive_digest = record.get("archive_digest", digest)
        if archive_digest != digest:
            raise ValueError("submission evidence digest does not match")
        evidence_digest = submission_evidence_digest(
            archive_digest,
            omitted_files,
        )
        if requires_binding_digest and "evidence_digest" not in record:
            raise ValueError("submission evidence binding digest is missing")
        if record.get("evidence_digest", evidence_digest) != evidence_digest:
            raise ValueError("submission evidence binding digest does not match")
        public_digest = public_by_identity.get(identity, {}).get(
            "submission_digest"
        )
        if public_digest is not None and public_digest != record.get(
            "submission_digest"
        ):
            raise ValueError("submission evidence does not match public runs")
        if (
            public_by_identity.get(identity, {}).get("submission_valid") is True
            and public_digest is not None
            and archive_digest != public_digest
            and not omitted_files
        ):
            raise ValueError(
                "valid submission archive digest does not match"
            )
        metadata = {
            name: value
            for name, value in record.items()
            if name not in {"files", "binary_files"}
        }
        if (
            PRIVATE_TEXT.search(json.dumps(metadata, sort_keys=True))
            or any(PRIVATE_TEXT.search(name) for name in files | binary_files)
            or any(PRIVATE_TEXT.search(value) for value in files.values())
        ):
            raise ValueError(
                "submission evidence contains private-looking text"
            )
    if len(set(identities)) != len(records):
        raise ValueError("submission identities are not unique")
    if set(identities) != expected:
        raise ValueError("submission identities do not match the plan")
    if identities != sorted(identities):
        raise ValueError(
            "submission records are not in deterministic order"
        )
    return len(records)


def _audit_retries(
    payload: dict[str, Any],
    expected: set[tuple[str, str, str, int]],
) -> tuple[int, Counter[str]]:
    if payload.get("schema_version") != "1.0":
        raise ValueError("generation retries have an unsupported schema")
    if payload.get("kind") != "clean_evaluation_generation_retries":
        raise ValueError("generation retries have an unsupported kind")
    records = [
        _mapping(item, "generation retry")
        for item in _list(payload.get("records"), "generation retries")
    ]
    if payload.get("retry_count") != len(records):
        raise ValueError(
            "generation retry_count does not match the records list"
        )
    ordered = sorted(
        records,
        key=lambda record: (
            str(record.get("agent")),
            str(record.get("model")),
            str(record.get("task")),
            int(record.get("seed") or 0),
            int(record.get("attempt") or 0),
        ),
    )
    if records != ordered:
        raise ValueError("generation retry records are not deterministic")

    attempts_by_identity: dict[
        tuple[str, str, str, int], list[int]
    ] = defaultdict(list)
    categories: Counter[str] = Counter()
    for record in records:
        if set(record) != RETRY_RECORD_KEYS:
            raise ValueError("generation retry has unexpected fields")
        identity = (
            str(record.get("agent")),
            str(record.get("model")),
            str(record.get("task")),
            int(record.get("seed") or 0),
        )
        if identity not in expected:
            raise ValueError(
                "generation retry identity does not match the plan"
            )
        attempt = record.get("attempt")
        if not isinstance(attempt, int) or attempt < 1:
            raise ValueError("generation retry attempt is not positive")
        attempts_by_identity[identity].append(attempt)

        category = record.get("failure_category")
        if category not in RETRY_CATEGORIES:
            raise ValueError(
                "generation retry has an unsupported failure category"
            )
        termination = record.get("termination")
        if (
            category == "provider_or_cli_error"
            and termination != "agent_error"
        ):
            raise ValueError(
                "provider or CLI retry has an inconsistent termination"
            )
        if (
            category == "missing_terminal_record"
            and termination is not None
        ):
            raise ValueError(
                "missing-record retry has a terminal reason"
            )
        categories[str(category)] += 1

        attempt_digest = record.get("attempt_digest")
        if (
            not isinstance(attempt_digest, str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", attempt_digest) is None
        ):
            raise ValueError("generation retry has an invalid digest")
        run_digest = record.get("run_record_digest")
        if run_digest is not None and (
            not isinstance(run_digest, str)
            or re.fullmatch(r"sha256:[0-9a-f]{64}", run_digest) is None
        ):
            raise ValueError(
                "generation retry has an invalid run-record digest"
            )
        if (
            category == "missing_terminal_record"
            and run_digest is not None
        ) or (
            category != "missing_terminal_record"
            and run_digest is None
        ):
            raise ValueError(
                "generation retry has inconsistent run-record evidence"
            )
        for name in ("tokens_used", "tool_calls", "duration_seconds"):
            value = record.get(name)
            if value is not None and (
                not isinstance(value, (int, float)) or value < 0
            ):
                raise ValueError(
                    f"generation retry has an invalid {name}"
                )
        if PRIVATE_TEXT.search(json.dumps(record, sort_keys=True)):
            raise ValueError(
                "generation retry contains private-looking text"
            )

    if any(
        attempts != list(range(1, len(attempts) + 1))
        for attempts in attempts_by_identity.values()
    ):
        raise ValueError(
            "generation retry attempts are not contiguous by identity"
        )
    return len(records), categories


def _audit_positive_controls(
    payload: dict[str, Any],
    expected_task_digests: dict[str, str],
    expected_tasks: set[str],
) -> dict[str, Any]:
    """Summarize the positive controls without admitting or rejecting a task.

    The positive control is a per-task diagnostic, not an admission gate. The
    curator builds it as a copy of the pinned source under the public names. A
    source that the curator cannot copy says nothing about whether a submission
    for the task can be scored, so a missing or failing control does not remove
    the task.

    The audit still enforces integrity. Every control must name a scored task
    and must carry that task's current digest, so a stale control cannot report
    on a package that has since changed.
    """

    records = [
        _mapping(item, "positive control")
        for item in _list(payload.get("records"), "positive controls")
    ]
    tasks = [str(record.get("task")) for record in records]
    if len(tasks) != len(set(tasks)):
        raise ValueError("positive controls name a task more than once")
    unknown = sorted(set(tasks) - expected_tasks)
    if unknown:
        raise ValueError(
            "positive controls name tasks outside the scored set: "
            + ", ".join(unknown)
        )
    passed = 0
    failed: list[str] = []
    not_buildable: list[str] = []
    for record in records:
        task = str(record.get("task"))
        digest = record.get("task_digest")
        if not isinstance(digest, str) or not digest:
            raise ValueError(f"positive control has no task digest for {task}")
        expected_digest = expected_task_digests.get(task)
        if expected_digest is not None and digest != expected_digest:
            raise ValueError(f"positive control is stale for {task}")
        expected_task_digests.setdefault(task, digest)
        if record.get("buildable") is False:
            not_buildable.append(task)
            continue
        checks = _mapping(record.get("checks"), "positive-control checks")
        if (
            record.get("behavior_equivalence_assessed") is True
            and record.get("behavior_pass") is True
            and record.get("error") is None
            and set(checks)
            == {
                "candidate_behavior_in_source",
                "source_behavior_in_candidate",
            }
            and set(checks.values()) == {"pass"}
        ):
            passed += 1
        else:
            failed.append(task)
    return {
        "attempted": len(records) - len(not_buildable),
        "passed": passed,
        "failed": sorted(failed),
        "not_buildable": sorted(not_buildable),
        "not_attempted": sorted(expected_tasks - set(tasks)),
    }


def _audit_negative_controls(
    payload: dict[str, Any], expected_task_digests: dict[str, str]
) -> dict[str, Any]:
    """Summarize the negative controls without admitting or rejecting a task.

    The evaluator builds a negative control from the same source copy as the
    positive control, so it covers the same packages. Coverage is therefore a
    subset of the scored set and never removes a task from it.

    A missed control or an execution error is a diagnostic result. The audit
    preserves that result and checks its identity and expected verdicts. It
    does not remove the task or invalidate unrelated campaign evidence.

    Schema 1.1 is the record of the published campaign, which called the
    comparison directly. Schema 2.0 scores each control through every check.
    """

    if payload.get("schema_version") == "2.0":
        return _audit_scored_negative_controls(payload, expected_task_digests)
    expected_controls = {
        "omit_nonstuttering_behavior",
        "add_initial_shape_change_behavior",
    }
    expected_verdicts = {
        "omit_nonstuttering_behavior": {
            "required_behavior": ["behavior_mismatch"],
            "extra_behavior": ["pass"],
        },
        "add_initial_shape_change_behavior": {
            "required_behavior": ["pass", "behavior_mismatch"],
            "extra_behavior": ["behavior_mismatch"],
        },
    }
    if payload.get("schema_version") != "1.1":
        raise ValueError("negative controls use an unsupported schema")
    records = [
        _mapping(item, "negative control")
        for item in _list(payload.get("records"), "negative controls")
    ]
    by_task: dict[str, set[str]] = defaultdict(set)
    detected = 0
    missed: list[str] = []
    errors: list[str] = []
    for record in records:
        task = str(record.get("task"))
        control = str(record.get("control"))
        by_task[task].add(control)
        identity = f"{task}/{control}"
        expected = expected_verdicts.get(control)
        observed = _mapping(
            record.get("observed_verdicts"),
            "observed negative-control verdicts",
        )
        if expected is None or record.get("expected_verdicts") != expected:
            raise ValueError("negative control has unexpected verdict rules")
        if record.get("task_digest") != expected_task_digests.get(task):
            raise ValueError("negative control is stale")
        if not isinstance(record.get("detected"), bool):
            raise ValueError("negative control detected value is not Boolean")
        if record.get("detected") is True:
            if record.get("error") is not None or any(
                observed.get(direction) not in allowed
                for direction, allowed in expected.items()
            ):
                raise ValueError("detected negative control is inconsistent")
            detected += 1
        elif record.get("error") is not None:
            errors.append(identity)
        else:
            missed.append(identity)
    unknown = sorted(set(by_task) - set(expected_task_digests))
    if unknown:
        raise ValueError(
            "negative controls name tasks outside the scored set: "
            + ", ".join(unknown)
        )
    partial = sorted(
        task
        for task, controls in by_task.items()
        if controls != expected_controls
    )
    if partial:
        raise ValueError(
            "negative-control matrix is incomplete for: " + ", ".join(partial)
        )
    return {
        "records": len(records),
        "detected": detected,
        "missed": sorted(missed),
        "errors": sorted(errors),
        "tasks_covered": len(by_task),
        "not_attempted": sorted(set(expected_task_digests) - set(by_task)),
    }


def _audit_scored_negative_controls(
    payload: dict[str, Any], expected_task_digests: dict[str, str]
) -> dict[str, Any]:
    """Check the controls that the complete evaluator scored."""

    targets = {
        "omit_nonstuttering_behavior": "required_behavior",
        "add_foreign_step": "extra_behavior",
    }
    known_outcomes = {
        "rejected",
        "missed",
        "rejected_for_another_reason",
        "no_verdict",
        "no_baseline",
        "not_buildable",
    }
    if not isinstance(payload.get("evaluator_image"), str) or not payload[
        "evaluator_image"
    ]:
        raise ValueError("negative controls name no evaluator image")
    outcomes: dict[str, Counter[str]] = {name: Counter() for name in targets}
    by_task: dict[str, set[str]] = defaultdict(set)
    detected = 0
    missed: list[str] = []
    undecided: list[str] = []
    errors: list[str] = []
    for item in _list(payload.get("records"), "negative controls"):
        record = _mapping(item, "negative control")
        task, control = str(record.get("task")), str(record.get("control"))
        identity = f"{task}/{control}"
        if control not in targets or record.get("target_check") != targets[control]:
            raise ValueError("negative control has an unexpected target check")
        if control in by_task[task]:
            raise ValueError(f"negative control is repeated: {identity}")
        by_task[task].add(control)
        if task not in expected_task_digests:
            raise ValueError(
                f"negative controls name tasks outside the scored set: {task}"
            )
        if record.get("task_digest") != expected_task_digests[task]:
            raise ValueError("negative control is stale")
        outcome = str(record.get("outcome"))
        if outcome not in known_outcomes:
            raise ValueError(f"negative control has an unknown outcome: {identity}")
        outcomes[control][outcome] += 1
        evidence = _mapping(record.get("evidence"), "negative control evidence")
        rejected = (
            outcome == "rejected"
            and record.get("error") is None
            and evidence.get(targets[control]) == "behavior_difference"
        )
        if record.get("detected") is not rejected:
            raise ValueError("detected negative control is inconsistent")
        if rejected:
            detected += 1
        elif record.get("error") is not None:
            errors.append(identity)
        elif outcome == "missed":
            missed.append(identity)
        else:
            undecided.append(identity)
    partial = sorted(
        task for task, controls in by_task.items() if controls != set(targets)
    )
    if partial:
        raise ValueError(
            "negative-control matrix is incomplete for: " + ", ".join(partial)
        )
    coverage = {}
    for control, counts in outcomes.items():
        planned = sum(counts.values())
        decided = counts["rejected"] + counts["missed"]
        coverage[control] = {
            "planned": planned,
            "decided": decided,
            "rejected": counts["rejected"],
            "verdict_coverage": decided / planned if planned else None,
            "rejection_rate": counts["rejected"] / decided if decided else None,
        }
    return {
        "records": sum(map(len, by_task.values())),
        "detected": detected,
        "missed": sorted(missed),
        "undecided": sorted(undecided),
        "errors": sorted(errors),
        "tasks_covered": len(by_task),
        "not_attempted": sorted(set(expected_task_digests) - set(by_task)),
        "coverage": coverage,
    }


def audit_clean_evaluation(
    *,
    plan_path: Path,
    tasks_path: Path,
    generation_checkpoint_path: Path,
    runs_path: Path,
    submissions_path: Path,
    retries_path: Path,
    summary_path: Path,
    findings_path: Path,
    process_path: Path,
    insights_path: Path,
    positive_controls_path: Path,
    negative_controls_path: Path,
) -> dict[str, Any]:
    """Return a public completion record or raise on an inconsistency."""

    plan = _mapping(_read(plan_path), "plan")
    tasks = [str(item) for item in _list(_read(tasks_path), "task set")]
    if len(tasks) != len(set(tasks)):
        raise ValueError("task set contains duplicates")
    expected = _planned_identities(plan, tasks)
    if plan.get("run_count") != len(expected):
        raise ValueError("plan run_count does not match its matrix")

    runs_payload = _mapping(_read(runs_path), "public records")
    evaluator_sources = _evaluator_sources(plan)
    expected_evaluator_image = str(plan["validated_evaluator_image"])
    evaluator_source_commit = str(plan["evaluator_source_commit"])
    runs, reached_score, task_digests = _audit_runs(
        runs_payload, expected, set(evaluator_sources)
    )
    eligible_runs = [
        run for run in runs if run.get("eligible_for_official_score") is True
    ]
    generation_count = _audit_generation_checkpoint(
        _mapping(_read(generation_checkpoint_path), "generation checkpoint"),
        expected,
        runs,
    )
    submission_count = _audit_submissions(
        _mapping(_read(submissions_path), "submissions"),
        expected,
        runs,
    )
    retry_count, retry_categories = _audit_retries(
        _mapping(_read(retries_path), "generation retries"),
        expected,
    )
    _audit_scoring_smoke(plan, runs, set(evaluator_sources))
    model_counts = Counter(str(run["model"]) for run in runs)
    summary = _mapping(_read(summary_path), "summary")
    _audit_summary(summary, runs, reached_score, model_counts)
    findings = _mapping(_read(findings_path), "findings")
    expected_attempts = len(
        _list(plan.get("seeds"), "plan seeds")
    )
    _audit_findings(
        findings,
        runs=runs,
        run_count=len(runs),
        tasks=tasks,
        model_counts=model_counts,
        expected_attempts=expected_attempts,
    )
    process = _mapping(_read(process_path), "process")
    trace_parse_errors, complete_process_traces = _audit_process(
        process, runs, expected, model_counts
    )
    insights = _mapping(_read(insights_path), "agent behavior insights")
    expected_insights = analyze_agent_behavior(
        runs_payload,
        process,
        expected_attempts=expected_attempts,
    )
    if insights != expected_insights:
        raise ValueError(
            "agent behavior insights do not match public evidence"
        )
    positive_controls = _audit_positive_controls(
        _mapping(_read(positive_controls_path), "positive controls"),
        task_digests,
        set(tasks),
    )
    if set(task_digests) != set(tasks):
        raise ValueError("public evidence does not pin every task digest")
    negative_controls = _audit_negative_controls(
        _mapping(_read(negative_controls_path), "negative controls"),
        task_digests,
    )
    result = {
        "schema_version": "1.1",
        "kind": "clean_evaluation_artifact_audit",
        "valid": True,
        "run_count": len(runs),
        "eligible_runs": len(eligible_runs),
        "evaluator_infrastructure_errors": len(runs) - len(eligible_runs),
        "generation_records": generation_count,
        "scored_runs": reached_score,
        "submission_invalid_runs": len(eligible_runs) - reached_score,
        "official_passes": sum(
            run.get("official_pass") is True for run in eligible_runs
        ),
        "submissions_archived": submission_count,
        "generation_retries": retry_count,
        "generation_retry_categories": dict(sorted(retry_categories.items())),
        "evaluator_image": expected_evaluator_image,
        "evaluator_source_commit": evaluator_source_commit,
        "docker_scoring_smoke": "pass",
        "runs_per_configuration": dict(sorted(model_counts.items())),
        "eligible_runs_per_configuration": dict(
            sorted(Counter(str(run["model"]) for run in eligible_runs).items())
        ),
        "task_count": len(tasks),
        "configuration_count": len(model_counts),
        "expected_attempts_per_model_task": expected_attempts,
        "complete_model_task_groups": _mapping(
            findings.get("repeated_run_stability"), "repeat stability"
        )["complete_model_task_pairs"],
        "positive_controls_attempted": positive_controls["attempted"],
        "positive_controls_passed": positive_controls["passed"],
        "positive_controls_failed": positive_controls["failed"],
        "positive_controls_not_buildable": positive_controls["not_buildable"],
        "positive_controls_not_attempted": positive_controls["not_attempted"],
        "negative_controls_attempted": negative_controls["records"],
        "negative_controls_detected": negative_controls["detected"],
        "negative_controls_missed": negative_controls["missed"],
        "negative_controls_errors": negative_controls["errors"],
        "negative_control_tasks_covered": negative_controls["tasks_covered"],
        "negative_controls_not_attempted": negative_controls["not_attempted"],
        "trace_parse_errors": trace_parse_errors,
        "complete_process_traces": complete_process_traces,
        "excluded_process_traces": len(runs) - complete_process_traces,
        "agent_behavior_insight_runs": len(eligible_runs),
        "privacy_checks": "pass",
        "evidence_digests": {
            "task_set": _digest(tasks_path),
            "generation_checkpoint": _digest(generation_checkpoint_path),
            "public_runs": _digest(runs_path),
            "agent_submissions": _digest(submissions_path),
            "generation_retries": _digest(retries_path),
            "summary": _digest(summary_path),
            "task_findings": _digest(findings_path),
            "agent_process": _digest(process_path),
            "agent_behavior_insights": _digest(insights_path),
            "positive_controls": _digest(positive_controls_path),
            "negative_controls": _digest(negative_controls_path),
        },
    }
    if "coverage" in negative_controls:
        result["negative_control_coverage"] = negative_controls["coverage"]
    if len(evaluator_sources) > 1:
        result["compatible_evaluator_images"] = [
            {
                "evaluator_image": image,
                "evaluator_source_commit": evaluator_sources[image],
            }
            for image in sorted(
                set(evaluator_sources) - {expected_evaluator_image}
            )
        ]
    return result
