from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from tla_agent_bench.io import directory_digest, load_model
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.evaluator.mutations import MutantCorpus
from tla_agent_bench.tla.toolchain import TlaToolchain, sany_succeeded
from tla_agent_bench.evaluator.traces import (
    TraceCorpus,
    TraceWitness,
    generate_trace_config,
    generate_trace_monitor,
    trace_module_name,
)
from tla_agent_bench.evaluator.validation import ValidationFailure


def _observable_api_stub(task: TaskSpec) -> str:
    constants = list(task.constants)
    variables = [item.name for item in task.observable.variables]
    actions = {item.name: item.parameters for item in task.observable.actions}
    operators = [
        name
        for name in task.observable.required_operators
        if name not in actions
    ]
    lines = ["---------------- MODULE Solution ----------------"]
    if task.allowed_modules:
        lines.append("EXTENDS " + ", ".join(task.allowed_modules))
    if constants:
        lines.append("CONSTANTS " + ", ".join(constants))
    lines.append("VARIABLES " + ", ".join(variables))
    lines.append("")
    for name, parameters in actions.items():
        suffix = f"({', '.join(parameters)})" if parameters else ""
        lines.append(f"{name}{suffix} == TRUE")
    for name in operators:
        lines.append(f"{name} == TRUE")
    lines.extend(["", "=" * 64, ""])
    return "\n".join(lines)


def audit_evaluator_api(
    task_root: Path,
    toolchain: TlaToolchain,
) -> dict:
    """Reject hidden checks that depend on undeclared candidate helpers."""
    task_root = task_root.resolve()
    task = load_model(task_root / "task.yaml", TaskSpec)
    private = task_root / "evaluator"
    module_paths = sorted(private.glob("*.tla"))
    if not module_paths:
        raise ValidationFailure("evaluator has no TLA+ modules")

    hidden_definitions: set[str] = set()
    definition_pattern = re.compile(
        r"^\s*([A-Za-z][A-Za-z0-9_]*)"
        r"(?:\([^)]*\))?\s*==",
        re.MULTILINE,
    )
    for module in module_paths:
        hidden_definitions.update(
            definition_pattern.findall(module.read_text(encoding="utf-8"))
        )
    public_names = (
        set(task.constants)
        | {item.name for item in task.observable.variables}
        | {item.name for item in task.observable.actions}
        | set(task.observable.required_operators)
    )
    directive_pattern = re.compile(
        r"^\s*(?:SPECIFICATION|INVARIANT|PROPERTY|CONSTRAINT)\s+"
        r"([A-Za-z][A-Za-z0-9_]*)\s*$",
        re.MULTILINE,
    )
    unknown_directives: dict[str, list[str]] = {}
    for config in sorted(private.glob("*.cfg")):
        names = directive_pattern.findall(config.read_text(encoding="utf-8"))
        unknown = sorted(set(names) - hidden_definitions - public_names)
        if unknown:
            unknown_directives[config.name] = unknown
    if unknown_directives:
        raise ValidationFailure(
            "evaluator configs reference operators outside the observable API "
            f"or hidden modules: {unknown_directives}"
        )

    with tempfile.TemporaryDirectory(prefix="tlabench-api-audit-") as raw:
        work = Path(raw)
        shutil.copytree(task_root / "public", work, dirs_exist_ok=True)
        for module in module_paths:
            shutil.copy2(module, work / module.name)
        (work / "Solution.tla").write_text(
            _observable_api_stub(task),
            encoding="utf-8",
        )
        failures: dict[str, dict] = {}
        for module in module_paths:
            result = toolchain.sany(module.name, work)
            if not sany_succeeded(result):
                failures[module.name] = {
                    "exit_code": result.exit_code,
                    "timed_out": result.timed_out,
                    "diagnostic": (result.stdout + "\n" + result.stderr)[-2000:],
                }
        if failures:
            raise ValidationFailure(
                "evaluator depends on candidate helpers outside the "
                f"observable API: {failures}"
            )
    return {
        "valid": True,
        "task_id": task.task_id,
        "modules": [path.name for path in module_paths],
        "configs": len(list(private.glob("*.cfg"))),
    }


def _record_digest(record: dict) -> str:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return f"sha256:{hashlib.sha256(encoded).hexdigest()}"


def _audit_trace(
    task_root: Path,
    golden_root: Path,
    task: TaskSpec,
    witness: TraceWitness,
    toolchain: TlaToolchain,
) -> tuple[str, dict]:
    name = trace_module_name(witness.witness_id)
    config_by_kind = {config.kind: config for config in task.configurations}
    task_config = config_by_kind[witness.config]
    with tempfile.TemporaryDirectory(prefix="tlabench-trace-audit-") as raw:
        work = Path(raw)
        shutil.copytree(golden_root, work, dirs_exist_ok=True)
        for source in sorted((task_root / "public").rglob("*")):
            if not source.is_file():
                continue
            target = work / source.relative_to(task_root / "public")
            if target.exists():
                raise ValidationFailure(
                    "a task public file collides with the golden submission during "
                    f"trace audit: {target.name}"
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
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
    golden_root: Path,
    toolchain: TlaToolchain,
    *,
    audit_output: Path,
    jobs: int = 1,
) -> dict:
    task_root = task_root.resolve()
    golden_root = golden_root.resolve()
    task = load_model(task_root / "task.yaml", TaskSpec)
    corpus_path = task_root / "evaluator" / "traces.yaml"
    corpus = load_model(corpus_path, TraceCorpus)
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        pairs = list(
            executor.map(
                lambda witness: _audit_trace(
                    task_root, golden_root, task, witness, toolchain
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
    corpus_path = task_root / "evaluator" / "mutants.yaml"
    corpus = load_model(corpus_path, MutantCorpus)
    payload = yaml.safe_load(corpus_path.read_text(encoding="utf-8"))
    records_by_id = {
        record["mutant_id"]: record for record in payload["mutants"]
    }
    audit_records: list[dict] = []
    evaluated_task_digests: set[str] = set()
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
        evaluated_task_digests.add(result["task_digest"])
        digest = f"sha256:{hashlib.sha256(raw).hexdigest()}"
        record = records_by_id[mutant.mutant_id]
        record["machine_distinguished"] = True
        record["audit_result_digest"] = digest
        record["failed_gates"] = failed_gates
        audit_records.append(
            {
                "mutant_id": mutant.mutant_id,
                "evaluated_task_digest": result["task_digest"],
                "submission_digest": result["submission_digest"],
                "result_digest": digest,
                "failed_gates": failed_gates,
                "evaluator_version": result["evaluator_version"],
            }
        )
    if len(evaluated_task_digests) != 1:
        raise ValidationFailure(
            "mutant results were produced from different task packages"
        )
    corpus_path.write_text(
        yaml.safe_dump(payload, sort_keys=False, width=120), encoding="utf-8"
    )
    final_task_digest = directory_digest(task_root)
    for record in audit_records:
        record["task_digest"] = final_task_digest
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
