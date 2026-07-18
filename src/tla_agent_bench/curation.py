from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from .io import load_model
from .models import TaskSpec
from .mutations import MutantCorpus
from .toolchain import TlaToolchain
from .traces import (
    TraceCorpus,
    TraceWitness,
    generate_trace_config,
    generate_trace_monitor,
    trace_module_name,
)
from .validation import ValidationFailure


def _record_digest(record: dict) -> str:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return f"sha256:{hashlib.sha256(encoded).hexdigest()}"


def _audit_trace(
    task_root: Path,
    oracle_root: Path,
    task: TaskSpec,
    witness: TraceWitness,
    toolchain: TlaToolchain,
) -> tuple[str, dict]:
    name = trace_module_name(witness.witness_id)
    config_by_kind = {config.kind: config for config in task.configurations}
    task_config = config_by_kind[witness.config]
    with tempfile.TemporaryDirectory(prefix="tlabench-trace-audit-") as raw:
        work = Path(raw)
        shutil.copytree(oracle_root, work, dirs_exist_ok=True)
        (work / f"{name}.tla").write_text(
            generate_trace_monitor(
                name,
                [variable.name for variable in task.observable.variables],
                witness,
            ),
            encoding="utf-8",
        )
        (work / f"{name}.cfg").write_text(
            generate_trace_config(task_root / task_config.config, witness),
            encoding="utf-8",
        )
        result = toolchain.tlc(
            f"{name}.tla",
            work,
            f"{name}.cfg",
            task_config.timeout_seconds,
            workers=1,
            check_deadlocks=False,
        )
        output = result.stdout + "\n" + result.stderr
        completed = (
            result.exit_code == 12
            and "Invariant TraceNotCompleted is violated" in output
        )
        validated = (
            completed if witness.kind == "positive" else result.exit_code == 0
        ) and not result.timed_out
        record = {
            "witness_id": witness.witness_id,
            "kind": witness.kind,
            "config": witness.config,
            "validated": validated,
            "exit_code": result.exit_code,
            "timed_out": result.timed_out,
            "states_found": result.states_found,
            "distinct_states": result.distinct_states,
        }
        record["result_digest"] = _record_digest(record)
        return witness.witness_id, record


def audit_trace_corpus(
    task_root: Path,
    oracle_root: Path,
    toolchain: TlaToolchain,
    *,
    audit_output: Path,
    jobs: int = 1,
) -> dict:
    task_root = task_root.resolve()
    oracle_root = oracle_root.resolve()
    task = load_model(task_root / "task.yaml", TaskSpec)
    corpus_path = task_root / "private/traces.yaml"
    corpus = load_model(corpus_path, TraceCorpus)
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        pairs = list(
            executor.map(
                lambda witness: _audit_trace(
                    task_root, oracle_root, task, witness, toolchain
                ),
                corpus.witnesses,
            )
        )
    records = dict(pairs)
    failed = [
        identifier
        for identifier, record in records.items()
        if not record["validated"]
    ]
    audit = {
        "schema_version": "1.0",
        "task_id": task.task_id,
        "validated_traces": len(records) - len(failed),
        "positive": sum(record["kind"] == "positive" for record in records.values()),
        "negative": sum(record["kind"] == "negative" for record in records.values()),
        "failed": failed,
        "records": records,
    }
    audit_output.parent.mkdir(parents=True, exist_ok=True)
    audit_output.write_text(
        json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if failed:
        raise ValidationFailure(
            f"trace audit failed: {', '.join(failed)}"
        )
    payload = yaml.safe_load(corpus_path.read_text(encoding="utf-8"))
    for witness in payload["witnesses"]:
        record = records[witness["witness_id"]]
        witness["machine_validated"] = True
        witness["audit_result_digest"] = record["result_digest"]
    corpus_path.write_text(
        yaml.safe_dump(payload, sort_keys=False, width=120), encoding="utf-8"
    )
    return audit


def record_mutant_audit(
    task_root: Path,
    results_root: Path,
    *,
    audit_output: Path,
) -> dict:
    task_root = task_root.resolve()
    results_root = results_root.resolve()
    corpus_path = task_root / "private/mutants.yaml"
    corpus = load_model(corpus_path, MutantCorpus)
    payload = yaml.safe_load(corpus_path.read_text(encoding="utf-8"))
    records_by_id = {
        record["mutant_id"]: record for record in payload["mutants"]
    }
    audit_records: list[dict] = []
    for mutant in corpus.mutants:
        result_path = results_root / f"{mutant.mutant_id}.json"
        if not result_path.is_file():
            raise ValidationFailure(f"missing evaluator result: {result_path}")
        raw = result_path.read_bytes()
        result = json.loads(raw)
        failed_gates = [
            gate["gate"] for gate in result["gates"] if not gate["passed"]
        ]
        if result["passed"] or not failed_gates:
            raise ValidationFailure(f"retained mutant survived: {mutant.mutant_id}")
        digest = f"sha256:{hashlib.sha256(raw).hexdigest()}"
        record = records_by_id[mutant.mutant_id]
        record["machine_distinguished"] = True
        record["audit_result_digest"] = digest
        record["failed_gates"] = failed_gates
        audit_records.append(
            {
                "mutant_id": mutant.mutant_id,
                "task_digest": result.get("task_digest"),
                "submission_digest": result["submission_digest"],
                "result_digest": digest,
                "failed_gates": failed_gates,
                "evaluator_version": result["evaluator_version"],
            }
        )
    corpus_path.write_text(
        yaml.safe_dump(payload, sort_keys=False, width=120), encoding="utf-8"
    )
    audit = {
        "schema_version": "1.0",
        "task_id": corpus.task_id,
        "retained_mutants": len(audit_records),
        "kill_rate": 1.0,
        "records": audit_records,
    }
    audit_output.parent.mkdir(parents=True, exist_ok=True)
    audit_output.write_text(
        json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return audit
