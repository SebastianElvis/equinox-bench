#!/usr/bin/env python3
"""Replay reusable-barrier traces against the pinned exact source candidate."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.traces import (  # noqa: E402
    TraceCorpus,
    TraceWitness,
    generate_trace_config,
    generate_trace_monitor,
    trace_module_name,
)


TASK_ID = "reusable-thread-barrier-core"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/specifications/barriers/Barrier.tla"
CONFIG = PACKAGE / "semantic-small.cfg"
CONTRACT = PACKAGE / "semantic-contract.yaml"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
IDENTITY = ROOT / "registry/declared-surface-gold-probe-smallest10.json"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
CORPUS = PACKAGE / "trace-corpus.yaml"
AUDIT = PACKAGE / "trace-replay-audit.json"
IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
STATES_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def converter_module():
    path = ROOT / "scripts/build_reusable_thread_barrier_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("reusable_thread_barrier_converter", path)
    assert spec is not None and spec.loader is not None
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def validate_inputs() -> dict[str, Any]:
    report = load_json(IDENTITY)
    tasks = report.get("tasks")
    matches = [item for item in tasks if item.get("task_id") == TASK_ID] if isinstance(tasks, list) else []
    if len(matches) != 1:
        raise ValueError("exact identity task is absent or duplicated")
    task = matches[0]
    if (task.get("classification") != "pass" or task.get("semantic_pass") is not True
            or task.get("semantic_equivalence_assessed") is not True):
        raise ValueError("exact identity did not pass")
    if task.get("source_sha256") != sha256(SOURCE):
        raise ValueError("exact identity source hash differs")
    dossier = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    if (dossier.get("evidence", {}).get("gold_report", {}).get("path")
            != IDENTITY.relative_to(ROOT).as_posix()
            or dossier.get("evidence", {}).get("gold_report", {}).get("sha256") != sha256(IDENTITY)):
        raise ValueError("finite dossier exact identity binding differs")
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    if (not isinstance(contract, dict) or contract.get("oracle_module") != "Barrier"
            or contract.get("candidate_module") != "Solution" or contract.get("variables") != ["pc"]
            or contract.get("init_operator") != "Init" or contract.get("next_operator") != "Next"):
        raise ValueError("promoted semantic contract differs")
    if CONFIG.read_text(encoding="utf-8") != "CONSTANT N = 6\n":
        raise ValueError("promoted exact finite configuration differs")
    inspected = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if inspected != IMAGE_ID:
        raise ValueError("Docker image ID differs")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum",
         IMAGE_ID, "/opt/tla/tla2tools.jar"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("TLA+ Tools JAR differs")
    return task


def exact_solution(task: dict[str, Any]) -> bytes:
    source = SOURCE.read_bytes()
    matches = list(re.finditer(rb"(?m)^-+ MODULE Barrier -+$", source))
    if len(matches) != 1:
        raise ValueError("source module header is not unique")
    match = matches[0]
    replacement = match.group(0).replace(b"Barrier", b"Solution", 1)
    candidate = source[:match.start()] + replacement + source[match.end():]
    if hashlib.sha256(candidate).hexdigest() != task.get("header_rename", {}).get("candidate_sha256"):
        raise ValueError("header-only exact candidate hash differs")
    return candidate


def deterministic_record(record: dict[str, Any]) -> dict[str, Any]:
    content = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {**record, "result_digest": "sha256:" + hashlib.sha256(content).hexdigest()}


def replay_one(work: Path, witness: TraceWitness) -> dict[str, Any]:
    name = trace_module_name(witness.witness_id)
    (work / f"{name}.tla").write_text(generate_trace_monitor(name, ["pc"], witness), encoding="utf-8")
    (work / f"{name}.cfg").write_text(generate_trace_config(CONFIG, witness), encoding="utf-8")
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8", "--memory", "16g",
        "-v", f"{work}:/model", "-w", "/model", "--entrypoint", "java", IMAGE_ID,
        "-Xmx12g", "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-deadlock", "-config", f"{name}.cfg", name,
    ]
    try:
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        timed_out = False
        output = run.stdout + "\n" + run.stderr
    except subprocess.TimeoutExpired as error:
        run = None
        timed_out = True
        output = (error.stdout or "") + "\n" + (error.stderr or "")
    completed = (run is not None and run.returncode == 12
                 and "Invariant TraceNotCompleted is violated" in output)
    validated = not timed_out and (completed if witness.kind == "positive"
                                   else run is not None and run.returncode == 0)
    stats = STATES_RE.findall(output)
    depths = DEPTH_RE.findall(output)
    return deterministic_record({
        "witness_id": witness.witness_id,
        "kind": witness.kind,
        "validated": validated,
        "trace_completed": completed,
        "exit_code": None if run is None else run.returncode,
        "timed_out": timed_out,
        "states_generated": int(stats[-1][0]) if stats else None,
        "distinct_states": int(stats[-1][1]) if stats else None,
        "depth": int(depths[-1]) if depths else None,
    })


def build(*, expected_image: str | None = None) -> dict[str, Any]:
    task = validate_inputs()
    if expected_image is not None and expected_image != IMAGE_ID:
        raise ValueError("existing replay audit image differs")
    corpus = TraceCorpus.model_validate(converter_module().build(include_audit=False))
    with tempfile.TemporaryDirectory(prefix="reusable-thread-barrier-replay-") as raw:
        work = Path(raw)
        (work / "Solution.tla").write_bytes(exact_solution(task))
        records: dict[str, dict[str, Any]] = {}
        with exclusive_host_probe_lock():
            for witness in corpus.witnesses:
                records[witness.witness_id] = replay_one(work, witness)
    failed = sorted(name for name, record in records.items() if not record["validated"])
    audit = {
        "schema_version": "1.0",
        "artifact_kind": "exact_source_projected_trace_replay_audit",
        "task_id": TASK_ID,
        "diagnostic_only": True,
        "official_pass": None,
        "inputs": {
            "source_sha256": sha256(SOURCE),
            "semantic_contract_sha256": sha256(CONTRACT),
            "semantic_small_config_sha256": sha256(CONFIG),
            "finite_evaluation_dossier_sha256": sha256(DOSSIER),
            "exact_source_identity_sha256": sha256(IDENTITY),
            "positive_trace_basis_sha256": sha256(POSITIVE),
            "negative_trace_basis_sha256": sha256(NEGATIVE),
        },
        "exact_candidate": {
            "method": "single_reversible_module_header_rename",
            "source_module": "Barrier",
            "candidate_module": "Solution",
            "candidate_sha256": task["header_rename"]["candidate_sha256"],
            "finite_config": "CONSTANT N = 6",
        },
        "execution": {
            "docker_image": "tla-agent-bench:semantic-current",
            "docker_image_id": IMAGE_ID,
            "network": "none",
            "cpus": 8,
            "memory_gib": 16,
            "workers": 1,
            "max_heap_gib": 12,
            "timeout_seconds_per_trace": 120,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION,
            "tla_tools_sha256": TLAPLUS_TOOLS_SHA256,
        },
        "summary": {
            "traces": len(records),
            "positive": sum(item.kind == "positive" for item in corpus.witnesses),
            "negative": sum(item.kind == "negative" for item in corpus.witnesses),
            "validated": len(records) - len(failed),
            "failed": failed,
        },
        "records": records,
        "claims": {"official_pass": None, "calibration_acceptance": None},
    }
    if failed:
        raise ValueError("trace replay failed: " + ", ".join(failed))
    return audit


def rendered(**kwargs: Any) -> bytes:
    return (json.dumps(build(**kwargs), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    prior = load_json(AUDIT) if args.check and AUDIT.is_file() else None
    content = rendered(expected_image=prior.get("execution", {}).get("docker_image_id") if prior else None)
    if args.check:
        if not AUDIT.is_file() or AUDIT.read_bytes() != content:
            raise SystemExit(f"stale barrier replay audit: {AUDIT.relative_to(ROOT)}")
    else:
        AUDIT.write_bytes(content)
    corpus = converter_module().rendered(include_audit=True)
    if args.check:
        if not CORPUS.is_file() or CORPUS.read_bytes() != corpus:
            raise SystemExit(f"stale barrier trace corpus: {CORPUS.relative_to(ROOT)}")
    else:
        CORPUS.write_bytes(corpus)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
