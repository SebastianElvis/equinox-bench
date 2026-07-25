import json
import os
import shutil
from pathlib import Path

import pytest
import yaml

from tla_dataset_curator.curation import (
    audit_evaluator_api,
    audit_trace_corpus,
    record_mutant_audit,
)
from tla_agent_bench.io import directory_digest
from tla_agent_bench.models import ProcessResult
from tla_agent_bench.tla.toolchain import TlaToolchain, sany_succeeded
from tla_agent_bench.evaluator.validation import ValidationFailure

ROOT = Path(__file__).resolve().parents[1]


def _toolchain() -> TlaToolchain:
    configured = os.environ.get("TLAPLUS_JAR")
    jar = Path(configured) if configured else ROOT / "tools/tla2tools.jar"
    if not jar.is_file():
        pytest.skip("run scripts/fetch-tools to enable SANY integration tests")
    return TlaToolchain(jar)


def test_sany_semantic_errors_fail_despite_zero_exit() -> None:
    result = ProcessResult(
        command=["java", "tla2sany.SANY"],
        exit_code=0,
        duration_seconds=0.1,
        stdout="Semantic errors:\n*** Errors: 1\nUnknown operator",
    )
    assert not sany_succeeded(result)


def test_mutant_audit_records_final_and_evaluated_task_digests(
    tmp_path: Path,
) -> None:
    task = tmp_path / "task"
    private = task / "evaluator"
    private.mkdir(parents=True)
    (private / "mutants.yaml").write_text(
        "schema_version: '1.0'\n"
        "task_id: fixture\n"
        "mutants:\n"
        "  - mutant_id: dropped-guard\n"
        "    kind: dropped_guard\n"
        "    description: Guard omitted.\n"
        "    changed_assumption: Guard omitted.\n"
        "    distinguishing_witness: negative-guard\n"
        "    machine_distinguished: false\n"
        "    audit_result_digest: null\n"
        "    failed_gates: []\n",
        encoding="utf-8",
    )
    results = tmp_path / "results"
    results.mkdir()
    evaluated_digest = "sha256:" + "1" * 64
    (results / "dropped-guard.json").write_text(
        json.dumps(
            {
                "passed": False,
                "task_digest": evaluated_digest,
                "submission_digest": "sha256:" + "2" * 64,
                "evaluator_version": "test",
                "gates": [{"gate": "negative_exclusion", "passed": False}],
            }
        ),
        encoding="utf-8",
    )

    audit = record_mutant_audit(
        task,
        results,
        audit_output=tmp_path / "audit.json",
    )

    record = audit["records"][0]
    assert record["evaluated_task_digest"] == evaluated_digest
    assert record["task_digest"] == directory_digest(task)


def test_evaluator_api_audit_rejects_oracle_only_helper(
    tmp_path: Path,
) -> None:
    source = ROOT / "dataset/tasks/ring-credit-termination"
    task = tmp_path / "task"
    shutil.copytree(source, task)
    check = task / "evaluator/Check.tla"
    text = check.read_text(encoding="utf-8").replace(
        "HiddenSafety ==\n    /\\ TypeOK",
        "HiddenSafety ==\n    /\\ OracleOnlyHelper\n    /\\ TypeOK",
    )
    check.write_text(text, encoding="utf-8")

    with pytest.raises(ValidationFailure, match="outside the observable API"):
        audit_evaluator_api(task, _toolchain())


def test_trace_audit_loads_task_public_modules(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/ring-credit-termination"
    task = tmp_path / "task"
    shutil.copytree(source, task)
    traces = task / "evaluator/traces.yaml"
    payload = yaml.safe_load(traces.read_text(encoding="utf-8"))
    payload["witnesses"] = [payload["witnesses"][0]]
    traces.write_text(
        yaml.safe_dump(payload, sort_keys=False, width=120),
        encoding="utf-8",
    )

    audit = audit_trace_corpus(
        task,
        ROOT / "examples/submissions/ring-credit-termination/golden",
        _toolchain(),
        audit_output=tmp_path / "trace-audit.json",
    )

    assert audit["validated_traces"] == 1
    assert audit["failed"] == []
