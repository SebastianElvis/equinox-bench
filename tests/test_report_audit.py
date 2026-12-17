from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import pytest

from tla_agent_bench.evaluator import Check
from tla_agent_bench.report.audit import (
    _audit_negative_controls,
    audit_clean_evaluation,
)
from tla_agent_bench.report.insights import analyze_agent_behavior
from tla_agent_bench.report.process import (
    FEATURE_NAMES,
    aggregate_process_records,
)
from tla_agent_bench.report.submissions import (
    submission_evidence_digest,
    submission_files_digest,
)


CHECKS = {check.value: "pass" for check in Check}


def _write(path: Path, value: Any) -> Path:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def _artifacts(tmp_path: Path) -> dict[str, Path]:
    submission_records = []
    for seed in (1, 2, 3):
        files = {
            "Solution.cfg": "SPECIFICATION Spec\n",
            "Solution.tla": (
                "---- MODULE Solution ----\n"
                "\\* condition:\n"
                f"RunSeed == {seed}\n"
                "====\n"
            ),
            "submission.json": (
                '{"entry_module":"Solution","configurations":'
                '["Solution.cfg"],"auxiliary_files":[]}\n'
            ),
        }
        submission_records.append(
            {
                "agent": "codex",
                "model": "model-a",
                "task": "task-a",
                "seed": seed,
                "submission_digest": submission_files_digest(files),
                "files": files,
            }
        )
    runs = [
        {
            "agent": "codex",
            "model": "model-a",
            "task": "task-a",
            "seed": seed,
            "termination": "completed",
            "tokens_used": 100,
            "tool_calls": 2,
            "duration_seconds": 3,
            "budget_compliant": True,
            "reasoning_effort": "high",
            "token_enforcement": {},
            "cli_version": "1.0",
            "limits": {},
            "submission_valid": True,
            "eligible_for_official_score": True,
            "official_pass": True,
            "evaluator_error": None,
            "evaluator_image": (
                "tla-agent-bench:local@sha256:" + "a" * 64
            ),
            "submission_error": None,
            "checks": CHECKS,
            "task_digest": "sha256:task-a",
        }
        for seed in (1, 2, 3)
    ]
    for run, submission in zip(runs, submission_records, strict=True):
        run["submission_digest"] = submission["submission_digest"]
        run["evaluator_version"] = "0.1.0"
    runs[-1].update(
        {
            "submission_valid": False,
            "official_pass": False,
            "submission_error": "submission validation error",
            "checks": {},
        }
    )
    runs[-1].pop("task_digest")
    generation_records = [
        {
            "agent": run["agent"],
            "model": run["model"],
            "task": run["task"],
            "seed": run["seed"],
            "termination": run["termination"],
            "exit_code": 0,
            "agent_completed": True,
            "usage_verified": True,
            "tokens_used": run["tokens_used"],
            "tool_calls": run["tool_calls"],
            "duration_seconds": run["duration_seconds"],
            "budget_compliant": run["budget_compliant"],
            "reasoning_effort": run["reasoning_effort"],
            "token_enforcement": run["token_enforcement"],
            "cli_version": run["cli_version"],
            "limits": run["limits"],
            "submission_valid": run["submission_valid"],
            "eligible_for_official_score": True,
            "submission_error": run["submission_error"],
        }
        for run in runs
    ]
    process_records = [
        {
            **{name: 0 for name in FEATURE_NAMES},
            "agent": "codex",
            "model": "model-a",
            "task": "task-a",
            "seed": seed,
            "outcome": "failed" if seed == 3 else "passed",
            "failure_signature": (
                "no_check_reached" if seed == 3 else "passed_every_check"
            ),
            "submission_valid": seed != 3,
            "submission_error_category": (
                "other_validation_error" if seed == 3 else None
            ),
            "trace_complete": True,
        }
        for seed in (1, 2, 3)
    ]
    process_payload = {
        "schema_version": "1.3",
        "kind": "privacy_safe_agent_process_evidence",
        "run_records": process_records,
        **aggregate_process_records(process_records),
    }
    return {
        "plan_path": _write(
            tmp_path / "plan.json",
            {
                "run_count": 3,
                "seeds": [1, 2, 3],
                "validated_evaluator_image": (
                    "tla-agent-bench:local@sha256:" + "a" * 64
                ),
                "evaluator_source_commit": "b" * 40,
                "docker_scoring_smoke": {
                    "agent": "codex",
                    "model": "model-a",
                    "task": "task-a",
                    "seed": 1,
                    "all_five_checks": "pass",
                    "evaluator_image": (
                        "tla-agent-bench:local@sha256:" + "a" * 64
                    ),
                    "evaluator_version": "0.1.0",
                    "task_digest": "sha256:task-a",
                    "submission_digest": submission_records[0][
                        "submission_digest"
                    ],
                },
                "configurations": [
                    {"agent": "codex", "model": "model-a"}
                ],
            },
        ),
        "tasks_path": _write(tmp_path / "tasks.json", ["task-a"]),
        "generation_checkpoint_path": _write(
            tmp_path / "generation-checkpoint.json",
            {
                "schema_version": "1.0",
                "kind": "clean_evaluation_generation_checkpoint",
                "run_count": 3,
                "eligible_run_count": 3,
                "records": generation_records,
            },
        ),
        "runs_path": _write(
            tmp_path / "runs.json",
            {"run_count": 3, "runs": runs},
        ),
        "submissions_path": _write(
            tmp_path / "submissions.json",
            {
                "schema_version": "1.0",
                "kind": "clean_evaluation_agent_submissions",
                "run_count": 3,
                "records": submission_records,
            },
        ),
        "retries_path": _write(
            tmp_path / "retries.json",
            {
                "schema_version": "1.0",
                "kind": "clean_evaluation_generation_retries",
                "retry_count": 0,
                "records": [],
            },
        ),
        "summary_path": _write(
            tmp_path / "summary.json",
            {
                "generated_runs": 3,
                "eligible_runs": 3,
                "runs_that_reached_a_score": 2,
                "overall": {"eligible": 3, "passed": 2},
                "by_agent": {
                    "model-a": {
                        "eligible": 3,
                        "pass_at_k": {"task_cluster_95_ci": [0.0, 1.0]},
                    }
                },
                "by_task": {"task-a": {"eligible": 3}},
            },
        ),
        "findings_path": _write(
            tmp_path / "findings.json",
            {
                "eligible_runs": 3,
                "task_count": 1,
                "task_features": [
                    {
                        "task_id": "task-a",
                        "canonical_example": False,
                    }
                ],
                "primary_noncanonical_effectiveness_efficiency": {
                    "overall": {
                        "tasks": 1,
                        "passed": 2,
                        "eligible": 3,
                        "pass_at_k": 1.0,
                        "recorded_token_runs": 3,
                        "total_tokens": 300.0,
                        "successful_runs_per_million_tokens": (
                            1_000_000 * 2 / 300
                        ),
                    },
                    "by_model": {
                        "model-a": {
                            "tasks": 1,
                            "passed": 2,
                            "eligible": 3,
                                "pass_at_k": 1.0,
                            "recorded_token_runs": 3,
                            "total_tokens": 300.0,
                            "successful_runs_per_million_tokens": (
                                1_000_000 * 2 / 300
                            ),
                        }
                    },
                },
                "all_task_effectiveness_efficiency": {
                    "overall": {
                        "tasks": 1,
                        "passed": 2,
                        "eligible": 3,
                        "pass_at_k": 1.0,
                        "recorded_token_runs": 3,
                        "total_tokens": 300.0,
                        "successful_runs_per_million_tokens": (
                            1_000_000 * 2 / 300
                        ),
                    },
                    "by_model": {
                        "model-a": {
                            "tasks": 1,
                            "passed": 2,
                            "eligible": 3,
                                "pass_at_k": 1.0,
                            "recorded_token_runs": 3,
                            "total_tokens": 300.0,
                            "successful_runs_per_million_tokens": (
                                1_000_000 * 2 / 300
                            ),
                        }
                    },
                },
                "failure_signatures": {
                    "no_check_reached": 1,
                    "passed_every_check": 2,
                },
                "failure_signatures_by_model": {
                    "model-a": {
                        "no_check_reached": 1,
                        "passed_every_check": 2,
                    }
                },
                "task_outcomes": {
                    "task-a": {
                        "eligible": 3,
                        "failure_signatures": {
                            "no_check_reached": 1,
                            "passed_every_check": 2,
                        },
                        "by_model": {
                            "model-a": {
                                "eligible": 3,
                                "failure_signatures": {
                                    "no_check_reached": 1,
                                    "passed_every_check": 2,
                                },
                            }
                        },
                    }
                },
                "repeated_run_stability": {
                    "expected_attempts": 3,
                    "complete_model_task_pairs": 1,
                    "incomplete_model_task_pairs": 0,
                },
                "repeated_run_stability_by_model": {
                    "model-a": {
                        "complete_model_task_pairs": 1,
                        "incomplete_model_task_pairs": 0,
                    }
                },
            },
        ),
        "process_path": _write(
            tmp_path / "process.json",
            process_payload,
        ),
        "insights_path": _write(
            tmp_path / "insights.json",
            analyze_agent_behavior({"runs": runs}, process_payload),
        ),
        "positive_controls_path": _write(
            tmp_path / "positive.json",
            {
                "records": [
                    {
                        "task": "task-a",
                        "behavior_equivalence_assessed": True,
                        "behavior_pass": True,
                        "error": None,
                        "task_digest": "sha256:task-a",
                        "checks": {
                            "candidate_behavior_in_source": "pass",
                            "source_behavior_in_candidate": "pass",
                        },
                    }
                ]
            },
        ),
        "negative_controls_path": _write(
            tmp_path / "negative.json",
            {
                "schema_version": "1.1",
                "records": [
                    {
                        "task": "task-a",
                        "control": control,
                        "detected": True,
                        "error": None,
                        "task_digest": "sha256:task-a",
                        "expected_verdicts": expected,
                        "observed_verdicts": observed,
                    }
                    for control, expected, observed in (
                        (
                            "omit_nonstuttering_behavior",
                            {
                                "required_behavior": ["behavior_mismatch"],
                                "extra_behavior": ["pass"],
                            },
                            {
                                "required_behavior": "behavior_mismatch",
                                "extra_behavior": "pass",
                            },
                        ),
                        (
                            "add_initial_shape_change_behavior",
                            {
                                "required_behavior": [
                                    "pass",
                                    "behavior_mismatch",
                                ],
                                "extra_behavior": ["behavior_mismatch"],
                            },
                            {
                                "required_behavior": "behavior_mismatch",
                                "extra_behavior": "behavior_mismatch",
                            },
                        ),
                    )
                ]
            },
        ),
    }


def test_clean_artifact_audit_cross_checks_the_full_matrix(
    tmp_path: Path,
) -> None:
    result = audit_clean_evaluation(**_artifacts(tmp_path))
    evidence_digests = result.pop("evidence_digests")

    assert result == {
        "schema_version": "1.1",
        "kind": "clean_evaluation_artifact_audit",
        "valid": True,
        "run_count": 3,
        "eligible_runs": 3,
        "evaluator_infrastructure_errors": 0,
        "generation_records": 3,
        "scored_runs": 2,
        "submission_invalid_runs": 1,
        "official_passes": 2,
        "submissions_archived": 3,
        "generation_retries": 0,
        "generation_retry_categories": {},
        "evaluator_image": (
            "tla-agent-bench:local@sha256:" + "a" * 64
        ),
        "evaluator_source_commit": "b" * 40,
        "docker_scoring_smoke": "pass",
        "runs_per_configuration": {"model-a": 3},
        "eligible_runs_per_configuration": {"model-a": 3},
        "task_count": 1,
        "configuration_count": 1,
        "expected_attempts_per_model_task": 3,
        "complete_model_task_groups": 1,
        "positive_controls_attempted": 1,
        "positive_controls_passed": 1,
        "positive_controls_failed": [],
        "positive_controls_not_buildable": [],
        "positive_controls_not_attempted": [],
        "negative_controls_detected": 2,
        "negative_controls_attempted": 2,
        "negative_controls_missed": [],
        "negative_controls_errors": [],
        "negative_control_tasks_covered": 1,
        "negative_controls_not_attempted": [],
        "trace_parse_errors": 0,
        "complete_process_traces": 3,
        "excluded_process_traces": 0,
        "agent_behavior_insight_runs": 3,
        "privacy_checks": "pass",
    }
    assert set(evidence_digests) == {
        "task_set",
        "generation_checkpoint",
        "public_runs",
        "agent_submissions",
        "generation_retries",
        "summary",
        "task_findings",
        "agent_process",
        "agent_behavior_insights",
        "positive_controls",
        "negative_controls",
    }
    assert all(
        value.startswith("sha256:") and len(value) == 71
        for value in evidence_digests.values()
    )


def test_clean_artifact_audit_accepts_a_bound_compatible_image(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    previous_image = "tla-agent-bench:local@sha256:" + "c" * 64
    plan = json.loads(paths["plan_path"].read_text(encoding="utf-8"))
    plan["compatible_evaluator_images"] = [
        {
            "evaluator_image": previous_image,
            "evaluator_source_commit": "d" * 40,
        }
    ]
    _write(paths["plan_path"], plan)
    runs = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    runs["runs"][1]["evaluator_image"] = previous_image
    _write(paths["runs_path"], runs)

    result = audit_clean_evaluation(**paths)

    assert result["compatible_evaluator_images"] == [
        {
            "evaluator_image": previous_image,
            "evaluator_source_commit": "d" * 40,
        }
    ]


def test_clean_artifact_audit_excludes_an_evaluator_error(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)

    runs_payload = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    runs_payload["runs"][1].update(
        {
            "eligible_for_official_score": False,
            "official_pass": None,
            "evaluator_error": "evaluator infrastructure error",
            "checks": {},
        }
    )
    for name in ("task_digest", "submission_digest", "evaluator_version"):
        runs_payload["runs"][1].pop(name)
    _write(paths["runs_path"], runs_payload)

    summary = json.loads(paths["summary_path"].read_text(encoding="utf-8"))
    summary.update({"eligible_runs": 2, "runs_that_reached_a_score": 1})
    summary["overall"].update({"eligible": 2, "passed": 1})
    summary["by_agent"]["model-a"]["eligible"] = 2
    summary["by_task"]["task-a"]["eligible"] = 2
    _write(paths["summary_path"], summary)

    findings = json.loads(paths["findings_path"].read_text(encoding="utf-8"))
    findings.update(
        {
            "eligible_runs": 2,
            "planned_runs": 3,
            "evaluator_infrastructure_errors": 1,
        }
    )
    efficiency = {
        "tasks": 1,
        "passed": 1,
        "eligible": 2,
        "pass_at_k": 1.0,
        "recorded_token_runs": 2,
        "total_tokens": 200.0,
        "successful_runs_per_million_tokens": 5000.0,
    }
    for name in (
        "primary_noncanonical_effectiveness_efficiency",
        "all_task_effectiveness_efficiency",
    ):
        findings[name] = {
            "overall": efficiency,
            "by_model": {"model-a": efficiency},
        }
    signatures = {"no_check_reached": 1, "passed_every_check": 1}
    findings["failure_signatures"] = signatures
    findings["failure_signatures_by_model"] = {"model-a": signatures}
    task = findings["task_outcomes"]["task-a"]
    task.update({"eligible": 2, "failure_signatures": signatures})
    task["by_model"]["model-a"].update(
        {"eligible": 2, "failure_signatures": signatures}
    )
    findings["repeated_run_stability"].update(
        {"complete_model_task_pairs": 0, "incomplete_model_task_pairs": 1}
    )
    findings["repeated_run_stability_by_model"]["model-a"].update(
        {"complete_model_task_pairs": 0, "incomplete_model_task_pairs": 1}
    )
    _write(paths["findings_path"], findings)

    process = json.loads(paths["process_path"].read_text(encoding="utf-8"))
    process["run_records"][1].update(
        {"outcome": "ineligible", "failure_signature": "ineligible"}
    )
    process = {
        "schema_version": "1.3",
        "kind": "privacy_safe_agent_process_evidence",
        "run_records": process["run_records"],
        **aggregate_process_records(process["run_records"]),
    }
    _write(paths["process_path"], process)
    _write(
        paths["insights_path"],
        analyze_agent_behavior(runs_payload, process),
    )

    result = audit_clean_evaluation(**paths)

    assert result["run_count"] == 3
    assert result["eligible_runs"] == 2
    assert result["evaluator_infrastructure_errors"] == 1
    assert result["official_passes"] == 1
    assert result["complete_model_task_groups"] == 0


def test_clean_artifact_audit_rejects_private_run_text(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    payload["runs"][0]["cli_version"] = "/Users/reviewer/private"
    _write(paths["runs_path"], payload)

    with pytest.raises(ValueError, match="private-looking"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_an_unpinned_scoring_image(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    payload["runs"][0]["evaluator_image"] = "tla-agent-bench:local"
    _write(paths["runs_path"], payload)

    with pytest.raises(ValueError, match="pin the evaluator image"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_stale_generation_checkpoint(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["generation_checkpoint_path"].read_text(encoding="utf-8")
    )
    payload["records"][0]["tokens_used"] = 99
    _write(paths["generation_checkpoint_path"], payload)

    with pytest.raises(
        ValueError, match="generation checkpoint does not match"
    ):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_stale_budget_compliance(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    payload["runs"][0]["tokens_used"] = 250_001
    _write(paths["runs_path"], payload)

    with pytest.raises(ValueError, match="budget compliance"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_stale_scoring_smoke(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(paths["plan_path"].read_text(encoding="utf-8"))
    payload["docker_scoring_smoke"][
        "submission_digest"
    ] = "sha256:stale"
    _write(paths["plan_path"], payload)

    with pytest.raises(ValueError, match="smoke does not match"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_an_incomplete_attempt_group(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(paths["findings_path"].read_text(encoding="utf-8"))
    payload["repeated_run_stability"]["complete_model_task_pairs"] = 0
    payload["repeated_run_stability"]["incomplete_model_task_pairs"] = 1
    _write(paths["findings_path"], payload)

    with pytest.raises(ValueError, match="complete attempt groups"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_stale_control_digest(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["positive_controls_path"].read_text(encoding="utf-8")
    )
    payload["records"][0]["task_digest"] = "sha256:stale"
    _write(paths["positive_controls_path"], payload)

    with pytest.raises(ValueError, match="positive control is stale"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_private_text_in_a_binary_file(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["submissions_path"].read_text(encoding="utf-8")
    )
    record = payload["records"][0]
    record["binary_files"] = {
        "trace.bin": base64.b64encode(b"/Users/private/trace").decode("ascii")
    }
    record["archive_digest"] = submission_files_digest(
        record["files"], record["binary_files"]
    )
    _write(paths["submissions_path"], payload)

    with pytest.raises(ValueError, match="private-looking text"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_changed_omitted_file_digest(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["submissions_path"].read_text(encoding="utf-8")
    )
    record = payload["records"][0]
    archive_digest = submission_files_digest(record["files"])
    record["omitted_file_digests"] = {"probe.py": "a" * 64}
    record["evidence_digest"] = submission_evidence_digest(
        archive_digest,
        record["omitted_file_digests"],
    )
    record["omitted_file_digests"]["probe.py"] = "b" * 64
    _write(paths["submissions_path"], payload)

    with pytest.raises(ValueError, match="binding digest"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_requires_a_v12_binding_digest(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["submissions_path"].read_text(encoding="utf-8")
    )
    payload["schema_version"] = "1.2"
    _write(paths["submissions_path"], payload)

    with pytest.raises(ValueError, match="binding digest is missing"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_an_unknown_submission_schema(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["submissions_path"].read_text(encoding="utf-8")
    )
    payload["schema_version"] = "1.3"
    _write(paths["submissions_path"], payload)

    with pytest.raises(ValueError, match="unsupported schema"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_private_token_text(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["submissions_path"].read_text(encoding="utf-8")
    )
    payload["records"][0]["files"]["Solution.tla"] += (
        "\\* token: sk-secret at /tmp/tlabench-agent-123\n"
    )
    digest = submission_files_digest(payload["records"][0]["files"])
    payload["records"][0]["submission_digest"] = digest
    payload["records"][0]["archive_digest"] = digest
    run_payload = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    run_payload["runs"][0]["submission_digest"] = digest
    _write(paths["runs_path"], run_payload)
    _write(paths["submissions_path"], payload)

    with pytest.raises(ValueError, match="private-looking text"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_keeps_a_task_whose_positive_control_failed(
    tmp_path: Path,
) -> None:
    """A failed control reports the task; it no longer removes it."""

    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["positive_controls_path"].read_text(encoding="utf-8")
    )
    payload["records"][0]["behavior_pass"] = False
    payload["records"][0]["checks"]["candidate_behavior_in_source"] = (
        "behavior_mismatch"
    )
    _write(paths["positive_controls_path"], payload)

    audit = audit_clean_evaluation(**paths)

    assert audit["valid"] is True
    assert audit["task_count"] == 1
    assert audit["positive_controls_passed"] == 0
    assert audit["positive_controls_failed"] == ["task-a"]


def test_clean_artifact_audit_keeps_a_task_with_no_positive_control(
    tmp_path: Path,
) -> None:
    """A source that the curator cannot copy does not remove its task."""

    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["positive_controls_path"].read_text(encoding="utf-8")
    )
    payload["records"] = []
    _write(paths["positive_controls_path"], payload)

    audit = audit_clean_evaluation(**paths)

    assert audit["valid"] is True
    assert audit["task_count"] == 1
    assert audit["positive_controls_attempted"] == 0
    assert audit["positive_controls_not_attempted"] == ["task-a"]


def test_clean_artifact_audit_rejects_a_control_outside_the_scored_set(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["positive_controls_path"].read_text(encoding="utf-8")
    )
    payload["records"][0]["task"] = "task-z"
    _write(paths["positive_controls_path"], payload)

    with pytest.raises(ValueError, match="outside the scored set"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_missing_process_identity(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["process_path"].read_text(encoding="utf-8")
    )
    payload["run_records"][0]["seed"] = 4
    _write(paths["process_path"], payload)

    with pytest.raises(ValueError, match="identities do not match"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_stale_process_schema(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["process_path"].read_text(encoding="utf-8")
    )
    payload["schema_version"] = "1.1"
    _write(paths["process_path"], payload)

    with pytest.raises(ValueError, match="process evidence.*schema"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_stale_process_aggregate(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["process_path"].read_text(encoding="utf-8")
    )
    payload["overall"]["tlc_calls"]["total"] = 1
    _write(paths["process_path"], payload)

    with pytest.raises(ValueError, match="aggregate does not match"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_reports_an_incomplete_process_trace(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    process = json.loads(paths["process_path"].read_text(encoding="utf-8"))
    process["run_records"][0]["trace_parse_errors"] = 2
    process["run_records"][0]["trace_complete"] = False
    process.update(aggregate_process_records(process["run_records"]))
    _write(paths["process_path"], process)
    runs = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    insights = analyze_agent_behavior(runs, process)
    _write(paths["insights_path"], insights)

    result = audit_clean_evaluation(**paths)

    assert result["trace_parse_errors"] == 2
    assert result["complete_process_traces"] == 2
    assert result["excluded_process_traces"] == 1


def test_clean_artifact_audit_rejects_stale_agent_behavior_insights(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["insights_path"].read_text(encoding="utf-8")
    )
    payload["overall"]["official_passes"] = 0
    _write(paths["insights_path"], payload)

    with pytest.raises(ValueError, match="insights do not match"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_stale_process_outcome(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["process_path"].read_text(encoding="utf-8")
    )
    payload["run_records"][0]["outcome"] = "failed"
    _write(paths["process_path"], payload)

    with pytest.raises(ValueError, match="outcome does not match"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_a_changed_submission(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["submissions_path"].read_text(encoding="utf-8")
    )
    payload["records"][0]["files"]["Solution.tla"] += "\\* changed\n"
    _write(paths["submissions_path"], payload)

    with pytest.raises(ValueError, match="digest does not match"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_checks_generation_retries(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = {
        "schema_version": "1.0",
        "kind": "clean_evaluation_generation_retries",
        "retry_count": 1,
        "records": [
            {
                "agent": "codex",
                "model": "model-a",
                "task": "task-a",
                "seed": 1,
                "attempt": 1,
                "failure_category": "provider_or_cli_error",
                "termination": "agent_error",
                "exit_code": 1,
                "agent_completed": False,
                "usage_verified": True,
                "budget_compliant": True,
                "tokens_used": 20,
                "tool_calls": 3,
                "duration_seconds": 4.5,
                "finished_at": "2026-01-01T00:01:00Z",
                "cli_version": "1.0",
                "attempt_digest": "sha256:" + "c" * 64,
                "run_record_digest": "sha256:" + "d" * 64,
            }
        ],
    }
    _write(paths["retries_path"], payload)

    result = audit_clean_evaluation(**paths)

    assert result["generation_retries"] == 1
    assert result["generation_retry_categories"] == {
        "provider_or_cli_error": 1
    }


def test_clean_artifact_audit_rejects_a_private_retry_record(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["retries_path"].read_text(encoding="utf-8")
    )
    payload["retry_count"] = 1
    payload["records"] = [
        {
            "agent": "codex",
            "model": "model-a",
            "task": "task-a",
            "seed": 1,
            "attempt": 1,
            "failure_category": "provider_or_cli_error",
            "termination": "agent_error",
            "exit_code": 1,
            "agent_completed": False,
            "usage_verified": True,
            "budget_compliant": True,
            "tokens_used": 20,
            "tool_calls": 3,
            "duration_seconds": 4.5,
            "finished_at": "2026-01-01T00:01:00Z",
            "cli_version": "/Users/reviewer/private",
            "attempt_digest": "sha256:" + "c" * 64,
            "run_record_digest": "sha256:" + "d" * 64,
        }
    ]
    _write(paths["retries_path"], payload)

    with pytest.raises(ValueError, match="private-looking"):
        audit_clean_evaluation(**paths)


def test_clean_artifact_audit_rejects_private_submission_text(
    tmp_path: Path,
) -> None:
    paths = _artifacts(tmp_path)
    payload = json.loads(
        paths["submissions_path"].read_text(encoding="utf-8")
    )
    files = payload["records"][0]["files"]
    files["Solution.tla"] += "\\* /Users/reviewer/private\n"
    payload["records"][0]["submission_digest"] = submission_files_digest(
        files
    )
    _write(paths["submissions_path"], payload)
    runs = json.loads(paths["runs_path"].read_text(encoding="utf-8"))
    runs["runs"][0]["submission_digest"] = payload["records"][0][
        "submission_digest"
    ]
    _write(paths["runs_path"], runs)
    plan = json.loads(paths["plan_path"].read_text(encoding="utf-8"))
    plan["docker_scoring_smoke"]["submission_digest"] = payload["records"][0][
        "submission_digest"
    ]
    _write(paths["plan_path"], plan)

    with pytest.raises(ValueError, match="private-looking"):
        audit_clean_evaluation(**paths)


def _scored_control(control: str, target: str, **update: object) -> dict:
    other = {"required_behavior", "extra_behavior"} - {target}
    return {
        "task": "task-a",
        "task_digest": "sha256:task-a",
        "control": control,
        "target_check": target,
        "outcome": "rejected",
        "detected": True,
        "error": None,
        "evidence": {target: "behavior_difference", other.pop(): "agreement"},
        **update,
    }


def _scored_controls(**update: object) -> dict:
    return {
        "schema_version": "2.0",
        "evaluator_image": "sha256:image",
        "records": [
            _scored_control("omit_nonstuttering_behavior", "required_behavior"),
            _scored_control("add_foreign_step", "extra_behavior", **update),
        ],
    }


def test_the_audit_separates_coverage_from_the_rejection_rate() -> None:
    audited = _audit_negative_controls(
        _scored_controls(
            outcome="no_verdict",
            detected=False,
            evidence={
                "required_behavior": "agreement",
                "extra_behavior": "resource_limit",
            },
        ),
        {"task-a": "sha256:task-a", "task-b": "sha256:task-b"},
    )

    assert audited["detected"] == 1
    assert audited["missed"] == []
    assert audited["undecided"] == ["task-a/add_foreign_step"]
    assert audited["not_attempted"] == ["task-b"]
    assert audited["coverage"]["omit_nonstuttering_behavior"]["verdict_coverage"] == 1
    assert audited["coverage"]["add_foreign_step"] == {
        "planned": 1,
        "decided": 0,
        "rejected": 0,
        "verdict_coverage": 0,
        "rejection_rate": None,
    }


@pytest.mark.parametrize(
    ("update", "message"),
    [
        ({"task_digest": "sha256:old"}, "stale"),
        ({"target_check": "required_behavior"}, "unexpected target check"),
        (
            {
                "evidence": {
                    "required_behavior": "agreement",
                    "extra_behavior": "evaluation_error",
                }
            },
            "inconsistent",
        ),
        ({"outcome": "accepted", "detected": False}, "unknown outcome"),
    ],
)
def test_the_audit_rejects_an_inconsistent_scored_control(
    update: dict, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        _audit_negative_controls(
            _scored_controls(**update), {"task-a": "sha256:task-a"}
        )


def test_the_audit_counts_a_missed_control() -> None:
    audited = _audit_negative_controls(
        _scored_controls(
            outcome="missed",
            detected=False,
            evidence={
                "required_behavior": "agreement",
                "extra_behavior": "agreement",
            },
        ),
        {"task-a": "sha256:task-a"},
    )

    assert audited["missed"] == ["task-a/add_foreign_step"]
    assert audited["coverage"]["add_foreign_step"]["rejection_rate"] == 0


def test_the_audit_rejects_scored_controls_without_an_image() -> None:
    payload = _scored_controls()
    payload["evaluator_image"] = None
    with pytest.raises(ValueError, match="no evaluator image"):
        _audit_negative_controls(payload, {"task-a": "sha256:task-a"})
