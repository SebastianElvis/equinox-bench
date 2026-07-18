from tla_agent_bench.sandbox import redact_result


def test_public_result_redacts_check_ids_and_diagnostics() -> None:
    result = {
        "schema_version": "1.0",
        "task_id": "x",
        "submission_digest": "sha256:" + "0" * 64,
        "passed": False,
        "evaluator_version": "0.1.0",
        "metrics": {},
        "gates": [
            {
                "gate": "safety",
                "passed": False,
                "checks_run": 1,
                "summary": "0/1 checks passed.",
                "diagnostics": {"secret-mutant": {"states": 4}},
            }
        ],
    }
    public = redact_result(result)
    assert "diagnostics" not in public["gates"][0]
    assert "secret-mutant" not in str(public)

