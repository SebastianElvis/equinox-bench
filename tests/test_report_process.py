from __future__ import annotations

import json
from pathlib import Path

from tla_agent_bench.report.process import (
    analyze_agent_process,
    complete_agent_process_aggregate,
    trace_features,
)


def test_codex_trace_features_count_commands_without_returning_text(
    tmp_path: Path,
) -> None:
    trace = tmp_path / "events.jsonl"
    events = [
        {
            "type": "item.started",
            "item": {"type": "command_execution"},
        },
        {
            "type": "item.started",
            "item": {"type": "command_execution"},
        },
        {
            "type": "item.completed",
            "item": {
                "type": "command_execution",
                "command": (
                    "../tools/run-sany Solution.tla && "
                    "../tools/run-tlc -config Probe.cfg Solution &"
                ),
            },
        },
        {
            "type": "item.completed",
            "item": {
                "type": "file_change",
                "changes": [{"path": "submission/Solution.tla"}],
            },
        },
    ]
    trace.write_text(
        "\n".join(json.dumps(event) for event in events), encoding="utf-8"
    )

    features = trace_features(trace)

    assert features["sany_calls"] == 1
    assert features["tlc_calls"] == 1
    assert features["alternate_config_tlc_calls"] == 1
    assert features["diagnostic_variant_commands"] == 1
    assert features["background_shell_commands"] == 1
    assert features["parallel_tool_batches"] == 1
    assert features["solution_change_events"] == 1
    assert "Probe.cfg" not in json.dumps(features)


def test_claude_trace_and_aggregate_do_not_copy_sensitive_text(
    tmp_path: Path,
) -> None:
    root = tmp_path / "model"
    run = root / "run"
    run.mkdir(parents=True)
    sensitive = "private-command-fragment"
    events = [
        {
            "type": "rate_limit_event",
        },
        {
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "name": "Bash",
                        "input": {
                            "command": (
                                f"../tools/run-tlc Solution {sensitive}"
                            )
                        },
                    },
                    {
                        "type": "tool_use",
                        "name": "Edit",
                        "input": {
                            "file_path": "/private/work/Solution.tla"
                        },
                    },
                ]
            },
        },
        {
            "type": "result",
            "permission_denials": [{"tool_name": "Bash"}],
        },
        {
            "type": "user",
            "message": {
                "content": [
                    {
                        "type": "tool_result",
                        "content": "TLA tool request service timed out",
                    }
                ]
            },
        },
    ]
    (run / "event_log.jsonl").write_text(
        "\n".join(json.dumps(event) for event in events), encoding="utf-8"
    )
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "task-a",
                "run_seed": 1,
                "event_log": "event_log.jsonl",
                "eligible_for_official_score": True,
                "submission_valid": True,
                "submission_error": None,
                "official_pass": True,
                "score": {"passed": True},
            }
        ),
        encoding="utf-8",
    )

    aggregate = analyze_agent_process([root])
    encoded = json.dumps(aggregate)

    assert aggregate["overall"]["runs"] == 1
    assert aggregate["run_records"][0] == {
        "agent": "codex",
        "model": "model-a",
        "task": "task-a",
        "seed": 1,
        "outcome": "passed",
        "failure_signature": "passed_every_check",
        "submission_valid": True,
        "submission_error_category": None,
        "trace_complete": True,
        "shell_commands": 1,
        "sany_calls": 0,
        "tlc_calls": 1,
        "alternate_config_tlc_calls": 0,
        "diagnostic_variant_commands": 0,
        "background_shell_commands": 0,
        "parallel_tool_batches": 1,
        "solution_change_events": 1,
        "tool_timeout_events": 1,
        "rate_limit_events": 1,
        "permission_denials": 1,
        "trace_parse_errors": 0,
    }
    assert aggregate["overall"]["tlc_calls"]["total"] == 1
    assert aggregate["overall"]["rate_limit_events"]["total"] == 1
    assert aggregate["overall"]["permission_denials"]["total"] == 1
    assert aggregate["overall"]["parallel_tool_batches"]["total"] == 1
    assert aggregate["overall"]["tool_timeout_events"]["total"] == 1
    assert aggregate["by_outcome"]["passed"]["runs"] == 1
    assert aggregate["by_model_outcome"]["model-a"]["passed"]["runs"] == 1
    assert aggregate["by_failure_signature"]["passed_every_check"][
        "runs"
    ] == 1
    assert aggregate["by_model_failure_signature"]["model-a"][
        "passed_every_check"
    ]["runs"] == 1
    assert complete_agent_process_aggregate(aggregate)
    assert complete_agent_process_aggregate(aggregate, expected_runs=1)
    assert not complete_agent_process_aggregate(aggregate, expected_runs=2)
    assert sensitive not in encoded


def test_process_evidence_marks_a_malformed_trace_as_incomplete(
    tmp_path: Path,
) -> None:
    root = tmp_path / "model"
    run = root / "run"
    run.mkdir(parents=True)
    (run / "event_log.jsonl").write_text(
        '{"type":"tool"}\nnot-json\n',
        encoding="utf-8",
    )
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "task-a",
                "run_seed": 1,
                "event_log": "event_log.jsonl",
                "eligible_for_official_score": True,
                "submission_valid": True,
                "submission_error": None,
                "official_pass": True,
                "score": {"passed": True},
            }
        ),
        encoding="utf-8",
    )

    aggregate = analyze_agent_process([root])

    assert aggregate["schema_version"] == "1.3"
    assert aggregate["run_records"][0]["trace_complete"] is False
    assert aggregate["run_records"][0]["trace_parse_errors"] == 1
    assert aggregate["overall"]["trace_parse_errors"]["total"] == 1
    assert complete_agent_process_aggregate(aggregate, expected_runs=1)


def test_pending_process_aggregate_is_not_complete(tmp_path: Path) -> None:
    root = tmp_path / "model"
    run = root / "run"
    run.mkdir(parents=True)
    (run / "event_log.jsonl").write_text("", encoding="utf-8")
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "task-a",
                "run_seed": 1,
                "event_log": "event_log.jsonl",
                "eligible_for_official_score": True,
                "submission_valid": True,
                "submission_error": None,
                "official_pass": False,
                "score": None,
            }
        ),
        encoding="utf-8",
    )

    aggregate = analyze_agent_process([root])

    assert not complete_agent_process_aggregate(aggregate)


def test_evaluator_exclusion_is_a_settled_process_outcome(
    tmp_path: Path,
) -> None:
    root = tmp_path / "model"
    run = root / "run"
    run.mkdir(parents=True)
    (run / "event_log.jsonl").write_text("", encoding="utf-8")
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "task-a",
                "run_seed": 1,
                "event_log": "event_log.jsonl",
                "eligible_for_official_score": False,
                "submission_valid": True,
                "submission_error": None,
                "official_pass": None,
                "evaluator_error": "required_behavior",
                "score": {"passed": False},
            }
        ),
        encoding="utf-8",
    )

    aggregate = analyze_agent_process([root])

    assert aggregate["run_records"][0]["outcome"] == "ineligible"
    assert complete_agent_process_aggregate(aggregate, expected_runs=1)


def test_process_features_group_by_public_failure_signature(
    tmp_path: Path,
) -> None:
    root = tmp_path / "model"
    run = root / "run"
    run.mkdir(parents=True)
    (run / "event_log.jsonl").write_text("", encoding="utf-8")
    checks = [
        {
            "check": name,
            "passed": name not in {"required_behavior", "extra_behavior"},
            "verdict": (
                "fail"
                if name in {"required_behavior", "extra_behavior"}
                else "pass"
            ),
        }
        for name in (
            "package_build",
            "execution",
            "multiple_state",
            "required_behavior",
            "extra_behavior",
        )
    ]
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "task-a",
                "run_seed": 1,
                "event_log": "event_log.jsonl",
                "eligible_for_official_score": True,
                "submission_valid": True,
                "submission_error": None,
                "official_pass": False,
                "score": {"passed": False, "checks": checks},
            }
        ),
        encoding="utf-8",
    )

    aggregate = analyze_agent_process([root])

    signature = "required_behavior__extra_behavior"
    assert aggregate["by_failure_signature"][signature]["runs"] == 1
    assert aggregate["by_model_failure_signature"]["model-a"][signature][
        "runs"
    ] == 1


def test_submission_error_output_keeps_only_a_category(tmp_path: Path) -> None:
    root = tmp_path / "model"
    run = root / "run"
    run.mkdir(parents=True)
    (run / "event_log.jsonl").write_text("", encoding="utf-8")
    sensitive = "SecretProbe.tla"
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "task-a",
                "run_seed": 1,
                "event_log": "event_log.jsonl",
                "eligible_for_official_score": True,
                "submission_valid": False,
                "submission_error": f"undeclared files: {sensitive}",
                "official_pass": False,
                "score": None,
            }
        ),
        encoding="utf-8",
    )

    aggregate = analyze_agent_process([root])
    encoded = json.dumps(aggregate)

    assert aggregate["overall"]["submission_error_categories"] == {
        "undeclared_files": 1
    }
    assert sensitive not in encoded


def test_process_records_have_deterministic_identity_order(
    tmp_path: Path,
) -> None:
    roots = []
    for agent, model, task, seed in (
        ("codex", "model-b", "task-b", 2),
        ("claude", "model-a", "task-a", 1),
        ("codex", "model-b", "task-a", 3),
    ):
        root = tmp_path / f"{agent}-{model}-{task}-{seed}"
        run = root / "run"
        run.mkdir(parents=True)
        (run / "event_log.jsonl").write_text("", encoding="utf-8")
        (run / "run.json").write_text(
            json.dumps(
                {
                    "agent": agent,
                    "model": model,
                    "task_id": task,
                    "run_seed": seed,
                    "event_log": "event_log.jsonl",
                    "eligible_for_official_score": True,
                    "submission_valid": True,
                    "submission_error": None,
                    "official_pass": True,
                    "score": {"passed": True},
                }
            ),
            encoding="utf-8",
        )
        roots.append(root)

    payload = analyze_agent_process(list(reversed(roots)))

    assert [
        (
            record["agent"],
            record["model"],
            record["task"],
            record["seed"],
        )
        for record in payload["run_records"]
    ] == [
        ("claude", "model-a", "task-a", 1),
        ("codex", "model-b", "task-a", 3),
        ("codex", "model-b", "task-b", 2),
    ]


def test_process_evidence_is_incomplete_with_duplicate_identity(
    tmp_path: Path,
) -> None:
    root = tmp_path / "model"
    run = root / "run"
    run.mkdir(parents=True)
    (run / "event_log.jsonl").write_text("", encoding="utf-8")
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": "codex",
                "model": "model-a",
                "task_id": "task-a",
                "run_seed": 1,
                "event_log": "event_log.jsonl",
                "eligible_for_official_score": True,
                "submission_valid": True,
                "submission_error": None,
                "official_pass": True,
                "score": {"passed": True},
            }
        ),
        encoding="utf-8",
    )
    payload = analyze_agent_process([root])
    payload["run_records"].append(dict(payload["run_records"][0]))
    payload["overall"]["runs"] = 2

    assert not complete_agent_process_aggregate(payload, expected_runs=2)
