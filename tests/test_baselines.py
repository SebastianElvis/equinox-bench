import json
from pathlib import Path

from tla_agent_bench.baselines import load_agent_runs, summarize_agent_runs


def test_ineligible_runs_do_not_enter_official_score(tmp_path: Path) -> None:
    base = {
        "agent": "codex",
        "model": "gpt-5.6-sol",
        "task_id": "x",
        "submission_valid": True,
        "budget_compliant": True,
        "agent_completed": True,
        "usage_verified": True,
        "termination_reason": "completed",
        "score": {"passed": True},
        "official_pass": True,
        "docker_resources": {
            "requested_cpus": 8,
            "requested_memory_bytes": 17_179_869_184,
            "effective_cpus": 10,
            "effective_memory_bytes": 17_179_869_184,
            "sufficient": True,
            "error": None,
        },
    }
    for seed in (1, 2, 3):
        directory = tmp_path / str(seed)
        directory.mkdir()
        payload = {
            **base,
            "run_seed": seed,
            "eligible_for_official_score": seed != 3,
            "official_pass": seed != 3,
        }
        (directory / "run.json").write_text(json.dumps(payload), encoding="utf-8")
    summary = summarize_agent_runs(tmp_path)["models"]["codex:gpt-5.6-sol"]
    assert summary["eligible_runs"] == 2
    assert summary["verified_three_run_tasks"] == 0
    assert summary["official_mean_pass_at_1"] is None


def test_insufficient_recorded_docker_capacity_overrides_eligibility(
    tmp_path: Path,
) -> None:
    payload = {
        "agent": "claude",
        "model": "claude-fable-5",
        "task_id": "x",
        "run_seed": 1,
        "submission_valid": True,
        "budget_compliant": True,
        "agent_completed": True,
        "usage_verified": True,
        "termination_reason": "completed",
        "score": {"passed": True},
        "eligible_for_official_score": True,
        "official_pass": True,
        "docker_resources": {
            "requested_cpus": 8,
            "requested_memory_bytes": 17_179_869_184,
            "effective_cpus": 10,
            "effective_memory_bytes": 8_321_515_520,
            "sufficient": False,
            "error": None,
        },
    }
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    loaded = load_agent_runs(tmp_path)
    assert loaded[0]["eligible_for_official_score"] is False
    assert loaded[0]["official_pass"] is None
    summary = summarize_agent_runs(tmp_path)["models"]["claude:claude-fable-5"]
    assert summary["eligible_runs"] == 0
    assert summary["eligible_passes"] == 0


def test_missing_docker_attestation_is_ineligible(tmp_path: Path) -> None:
    payload = {
        "agent": "codex",
        "model": "gpt-5.6-sol",
        "task_id": "legacy",
        "run_seed": 1,
        "submission_valid": True,
        "budget_compliant": True,
        "agent_completed": True,
        "usage_verified": True,
        "termination_reason": "completed",
        "score": {"passed": True},
        "eligible_for_official_score": True,
        "official_pass": True,
    }
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    summary = summarize_agent_runs(tmp_path)["models"]["codex:gpt-5.6-sol"]
    assert summary["eligible_runs"] == 0
    assert summary["eligible_passes"] == 0


def test_provider_agent_error_cannot_claim_score_eligibility(tmp_path: Path) -> None:
    payload = {
        "agent": "claude",
        "model": "claude-fable-5",
        "task_id": "minimalstdlib-lockfree-skiplist-reclamation",
        "run_seed": 1,
        "submission_valid": False,
        "budget_compliant": True,
        "agent_completed": False,
        "usage_verified": True,
        "termination_reason": "agent_error",
        "score": None,
        # These inconsistent values must fail closed in the aggregate scorer.
        "eligible_for_official_score": True,
        "official_pass": True,
        "docker_resources": {
            "requested_cpus": 8,
            "requested_memory_bytes": 17_179_869_184,
            "effective_cpus": 10,
            "effective_memory_bytes": 17_250_099_200,
            "sufficient": True,
            "error": None,
        },
    }
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    summary = summarize_agent_runs(tmp_path)["models"]["claude:claude-fable-5"]
    assert summary["eligible_runs"] == 0
    assert summary["ineligible_runs"] == 1
    assert summary["eligible_passes"] == 0
    assert summary["provisional_pass_rate"] is None
