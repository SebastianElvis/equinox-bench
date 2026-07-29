import json
from pathlib import Path

from tla_agent_bench.report.agents import summarize_agent_runs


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


def test_breakdowns_split_verified_tasks_by_every_reported_facet(
    tmp_path: Path,
) -> None:
    """`docs/EVALUATION.md` requires these four facets in the reported result."""

    tasks = [
        {
            "task_id": "pass",
            "domain": "distributed",
            "category": "consensus_smr",
            "difficulty": "hard",
            "has_liveness": True,
            "official_pass": True,
        },
        {
            "task_id": "fail",
            "domain": "concurrent",
            "category": "weak_memory",
            "difficulty": "expert",
            "has_liveness": False,
            "official_pass": False,
        },
    ]
    for task in tasks:
        for seed in (1, 2, 3):
            directory = tmp_path / f"{task['task_id']}-{seed}"
            directory.mkdir()
            payload = {
                **task,
                "agent": "codex",
                "model": "gpt-5.6-sol",
                "run_seed": seed,
                "termination_reason": "completed",
                "eligible_for_official_score": True,
            }
            (directory / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    breakdowns = summarize_agent_runs(tmp_path, bootstrap_replicates=100)["models"][
        "codex:gpt-5.6-sol"
    ]["breakdowns"]
    assert set(breakdowns) == {"difficulty", "domain", "liveness", "weak_memory"}
    assert breakdowns["domain"]["distributed"]["official_mean_pass_at_1"] == 1.0
    assert breakdowns["domain"]["concurrent"]["official_mean_pass_at_1"] == 0.0
    assert breakdowns["weak_memory"]["True"]["pass_at_3"] == 0.0
    assert breakdowns["weak_memory"]["False"]["pass_at_3"] == 1.0
    assert breakdowns["liveness"]["with_liveness"]["verified_three_run_tasks"] == 1
    assert set(breakdowns["difficulty"]) == {"hard", "expert"}


def test_breakdown_names_a_task_whose_record_omits_a_facet(tmp_path: Path) -> None:
    """A record without the facet must stay visible, not leave the report."""

    for seed in (1, 2, 3):
        directory = tmp_path / str(seed)
        directory.mkdir()
        payload = {
            "agent": "codex",
            "model": "gpt-5.6-sol",
            "task_id": "x",
            "run_seed": seed,
            "termination_reason": "completed",
            "eligible_for_official_score": True,
            "official_pass": True,
        }
        (directory / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    breakdowns = summarize_agent_runs(tmp_path, bootstrap_replicates=100)["models"][
        "codex:gpt-5.6-sol"
    ]["breakdowns"]
    assert breakdowns["domain"] == {"unrecorded": breakdowns["domain"]["unrecorded"]}
    assert breakdowns["domain"]["unrecorded"]["verified_three_run_tasks"] == 1
    assert breakdowns["weak_memory"]["unrecorded"]["official_mean_pass_at_1"] == 1.0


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
        # These inconsistent values must produce an explicit scoring error.
        "eligible_for_official_score": True,
        "official_pass": True,
    }
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    summary = summarize_agent_runs(tmp_path)["models"]["claude:claude-fable-5"]
    assert summary["eligible_runs"] == 0
    assert summary["ineligible_runs"] == 1
    assert summary["eligible_passes"] == 0
    assert summary["provisional_pass_rate"] is None
