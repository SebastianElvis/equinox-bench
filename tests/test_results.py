from tla_agent_bench.results import RunRecord, summarize


def test_three_run_summary_and_breakdowns() -> None:
    records = [
        RunRecord(
            task_id="a",
            lineage_id="la",
            run_seed=seed,
            passed=seed == 2,
            domain="distributed",
            provenance_kind="artifact",
            difficulty="hard",
            has_liveness=True,
            mode="tla",
        )
        for seed in (1, 2, 3)
    ]
    result = summarize(records, bootstrap_replicates=200)
    assert result["mean_pass_at_1"] == 1 / 3
    assert result["pass_at_3"] == 1.0
    assert result["verified_three_run_task_count"] == 1
    assert result["breakdowns"]["domain"]["distributed"] == 1 / 3

