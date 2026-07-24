#!/usr/bin/env python3
"""Replay asyncio lock witnesses against the exact pinned source candidate."""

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


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.task_eval import (  # noqa: E402
    TLAPLUS_TOOLS_SHA256,
    TLAPLUS_TOOLS_VERSION,
)
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.traces import (  # noqa: E402
    TraceCorpus,
    TraceWitness,
    generate_trace_config,
    generate_trace_monitor,
    trace_module_name,
)


TASK_ID = "asyncio-lock-cancel-holder-bug"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/asyncio-lock/step1.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
IDENTITY = PACKAGE / "analysis/semantic-validation/identity.yaml"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
CORPUS = PACKAGE / "trace-corpus.yaml"
AUDIT = PACKAGE / "trace-replay-audit.json"
IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
VARIABLES = ["lockState", "taskStates", "waiters"]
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
    path = ROOT / "src/tla_dataset_curator/evidence/build_asyncio_lock_cancel_holder_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("asyncio_trace_converter", path)
    assert spec is not None and spec.loader is not None
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def validate_inputs() -> dict[str, Any]:
    report = load_json(IDENTITY)
    matches = [
        item
        for item in report.get("tasks", [])
        if item.get("task_id") == TASK_ID
    ]
    if len(matches) != 1:
        raise ValueError("exact identity does not contain exactly this task")
    task = matches[0]
    if task.get("classification") != "pass" or task.get("semantic_pass") is not True:
        raise ValueError("exact identity did not pass")
    if task.get("source_sha256") != sha256(SOURCE):
        raise ValueError("exact identity source hash differs")
    dossier = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    if not isinstance(dossier, dict) or dossier.get("task_id") != TASK_ID:
        raise ValueError("finite dossier task differs")
    if dossier.get("finite_scope", {}).get("config_text_sha256") != sha256(CONFIG):
        raise ValueError("finite dossier config hash differs")
    identity_record = dossier.get("records", {}).get("identity_report", {})
    if identity_record.get("sha256") != sha256(IDENTITY):
        raise ValueError("finite dossier identity hash differs")
    graph_tool = load_json(POSITIVE).get("provenance", {}).get("toolchain", {})
    if (
        graph_tool.get("tla_tools_version") != TLAPLUS_TOOLS_VERSION
        or graph_tool.get("tla_tools_sha256") != TLAPLUS_TOOLS_SHA256
    ):
        raise ValueError("trace basis TLA+ toolchain differs")
    inspected = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if inspected != IMAGE_ID:
        raise ValueError("Docker resolved a different replay image ID")
    jar = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--entrypoint",
            "sha256sum",
            IMAGE_ID,
            "/opt/tla/tla2tools.jar",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("pinned TLA+ Tools JAR differs")
    return task


def exact_solution(task: dict[str, Any]) -> bytes:
    source = SOURCE.read_bytes()
    matches = list(re.finditer(rb"(?m)^-+ MODULE step1 -+$", source))
    if len(matches) != 1:
        raise ValueError("source module header is not unique")
    match = matches[0]
    replacement = match.group(0).replace(b"step1", b"Solution", 1)
    candidate = source[: match.start()] + replacement + source[match.end() :]
    expected = task.get("header_rename", {}).get("candidate_sha256")
    if hashlib.sha256(candidate).hexdigest() != expected:
        raise ValueError("header-only exact candidate hash differs")
    return candidate


def deterministic_record(record: dict[str, Any]) -> dict[str, Any]:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {
        **record,
        "result_digest": "sha256:" + hashlib.sha256(encoded).hexdigest(),
    }


def replay_one(work: Path, witness: TraceWitness) -> dict[str, Any]:
    name = trace_module_name(witness.witness_id)
    (work / f"{name}.tla").write_text(
        generate_trace_monitor(name, VARIABLES, witness), encoding="utf-8"
    )
    (work / f"{name}.cfg").write_text(
        generate_trace_config(CONFIG, witness), encoding="utf-8"
    )
    command = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--cpus",
        "8",
        "--memory",
        "16g",
        "-v",
        f"{work}:/model",
        "-w",
        "/model",
        "--entrypoint",
        "java",
        IMAGE_ID,
        "-Xmx12g",
        "-cp",
        "/opt/tla/tla2tools.jar",
        "tlc2.TLC",
        "-cleanup",
        "-workers",
        "1",
        "-deadlock",
        "-config",
        f"{name}.cfg",
        name,
    ]
    try:
        run = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, timeout=120
        )
        timed_out = False
        output = run.stdout + "\n" + run.stderr
    except subprocess.TimeoutExpired as error:
        run = None
        timed_out = True
        output = (error.stdout or "") + "\n" + (error.stderr or "")
    completed = (
        run is not None
        and run.returncode == 12
        and "Invariant TraceNotCompleted is violated" in output
    )
    validated = not timed_out and (
        completed
        if witness.kind == "positive"
        else run is not None and run.returncode == 0
    )
    stats = STATES_RE.findall(output)
    depths = DEPTH_RE.findall(output)
    record: dict[str, Any] = {
        "witness_id": witness.witness_id,
        "kind": witness.kind,
        "validated": validated,
        "trace_completed": completed,
        "exit_code": None if run is None else run.returncode,
        "timed_out": timed_out,
        "states_generated": int(stats[-1][0]) if stats else None,
        "distinct_states": int(stats[-1][1]) if stats else None,
        "depth": int(depths[-1]) if depths else None,
    }
    if not validated:
        record["diagnostic_output_tail"] = output[-2000:]
    return deterministic_record(record)


def build(*, expected_image: str | None = None) -> dict[str, Any]:
    task = validate_inputs()
    if expected_image is not None and expected_image != IMAGE_ID:
        raise ValueError("existing replay audit image differs")
    corpus = TraceCorpus.model_validate(converter_module().build(include_audit=False))
    with tempfile.TemporaryDirectory(prefix="asyncio-lock-trace-replay-") as raw:
        work = Path(raw)
        (work / "Solution.tla").write_bytes(exact_solution(task))
        records: dict[str, dict[str, Any]] = {}
        with exclusive_host_probe_lock():
            for witness in corpus.witnesses:
                records[witness.witness_id] = replay_one(work, witness)
    failed = sorted(
        name for name, record in records.items() if not record["validated"]
    )
    basis_tool = load_json(POSITIVE)["provenance"]["toolchain"]
    audit = {
        "schema_version": "1.0",
        "artifact_kind": "exact_source_projected_trace_replay_audit",
        "task_id": TASK_ID,
        "diagnostic_only": True,
        "official_pass": None,
        "inputs": {
            "source_sha256": sha256(SOURCE),
            "semantic_small_config_sha256": sha256(CONFIG),
            "exact_source_identity_sha256": sha256(IDENTITY),
            "finite_evaluation_dossier_sha256": sha256(DOSSIER),
            "positive_trace_basis_sha256": sha256(POSITIVE),
            "negative_trace_basis_sha256": sha256(NEGATIVE),
            "exact_candidate_sha256": task["header_rename"]["candidate_sha256"],
            "trace_basis_docker_image_id": basis_tool["docker_image_id"],
        },
        "execution": {
            "docker_image": IMAGE_ID,
            "docker_image_id": IMAGE_ID,
            "network": "none",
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
        "claims": {"official_pass": None},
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
    previous = load_json(AUDIT) if args.check and AUDIT.is_file() else None
    content = rendered(
        expected_image=(
            previous.get("execution", {}).get("docker_image_id")
            if previous
            else None
        )
    )
    if args.check:
        if not AUDIT.is_file() or AUDIT.read_bytes() != content:
            raise SystemExit(f"stale asyncio trace audit: {AUDIT.relative_to(ROOT)}")
    else:
        AUDIT.write_bytes(content)
    corpus = converter_module().rendered(include_audit=True)
    if args.check:
        if not CORPUS.is_file() or CORPUS.read_bytes() != corpus:
            raise SystemExit(f"stale asyncio trace corpus: {CORPUS.relative_to(ROOT)}")
    else:
        CORPUS.write_bytes(corpus)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
