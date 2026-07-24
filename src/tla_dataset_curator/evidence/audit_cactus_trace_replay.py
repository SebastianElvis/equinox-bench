#!/usr/bin/env python3
"""Replay all Cactus projected witnesses against the pinned exact source."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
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


TASK_ID = "cactus-double-buffer"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
CORPUS = PACKAGE / "trace-corpus.yaml"
AUDIT = PACKAGE / "trace-replay-audit.json"
SOURCE = PACKAGE / "upstream/tla/double_buffer/original/double_buffer.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
IDENTITY = PACKAGE / "analysis/semantic-validation/identity.yaml"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
ASSERTION_AUDIT = PACKAGE / "upstream-assertion-coverage.json"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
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
    path = ROOT / "src/tla_dataset_curator/evidence/build_cactus_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("cactus_trace_converter", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pinned_inputs() -> tuple[str, str]:
    identity = load_json(IDENTITY)
    tasks = identity.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1 or tasks[0].get("task_id") != TASK_ID:
        raise ValueError("exact-source identity does not contain exactly Cactus")
    task = tasks[0]
    if task.get("classification") != "pass" or task.get("semantic_pass") is not True:
        raise ValueError("Cactus exact-source identity has not passed")
    if task.get("source_sha256") != sha256(SOURCE):
        raise ValueError("exact-source identity source digest differs")
    dossier = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    if not isinstance(dossier, dict) or dossier.get("task_id") != TASK_ID:
        raise ValueError("finite-evaluation dossier identity differs")
    if dossier.get("finite_scope", {}).get("config_text_sha256") != sha256(CONFIG):
        raise ValueError("finite-evaluation dossier config digest differs")
    if (
        dossier.get("records", {}).get("identity_report", {}).get("sha256")
        != sha256(IDENTITY)
    ):
        raise ValueError("finite-evaluation dossier exact identity digest differs")
    assertion = load_json(ASSERTION_AUDIT)
    image_id = assertion.get("execution", {}).get("docker_image_id")
    image_label = assertion.get("execution", {}).get("docker_image")
    if not isinstance(image_id, str) or not image_id.startswith("sha256:"):
        raise ValueError("upstream assertion audit lacks a pinned Docker image ID")
    inspected = subprocess.run(
        ["docker", "image", "inspect", image_id, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if inspected != image_id:
        raise ValueError("Docker resolved a different image ID")
    jar = subprocess.run(
        [
            "docker", "run", "--rm", "--network", "none", "--entrypoint",
            "sha256sum", image_id, "/opt/tla/tla2tools.jar",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("pinned Docker image has a different TLA+ Tools JAR")
    return image_id, str(image_label)


def exact_solution() -> bytes:
    source = SOURCE.read_bytes()
    match = re.search(rb"(?m)^-+ MODULE double_buffer -+$", source)
    if match is None or len(re.findall(rb"(?m)^-+ MODULE double_buffer -+$", source)) != 1:
        raise ValueError("source has no unique double_buffer module header")
    replacement = re.sub(rb"double_buffer", b"Solution", match.group(0), count=1)
    candidate = source[: match.start()] + replacement + source[match.end() :]
    identity = load_json(IDENTITY)["tasks"][0]
    expected = identity.get("header_rename", {}).get("candidate_sha256")
    if hashlib.sha256(candidate).hexdigest() != expected:
        raise ValueError("header-only Solution bytes differ from exact identity evidence")
    return candidate


def deterministic_record(record: dict[str, Any]) -> dict[str, Any]:
    digest_source = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {**record, "result_digest": f"sha256:{hashlib.sha256(digest_source).hexdigest()}"}


def replay_one(work: Path, witness: TraceWitness, image_id: str) -> dict[str, Any]:
    name = trace_module_name(witness.witness_id)
    module = work / f"{name}.tla"
    config = work / f"{name}.cfg"
    module.write_text(
        generate_trace_monitor(
            name,
            list(witness.steps[0].pre),
            witness,
        ),
        encoding="utf-8",
    )
    config.write_text(generate_trace_config(CONFIG, witness), encoding="utf-8")
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8",
        "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
        "--entrypoint", "java", image_id, "-Xmx12g", "-cp",
        "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-deadlock", "-config", config.name, module.stem,
    ]
    try:
        run = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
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
        completed if witness.kind == "positive" else run is not None and run.returncode == 0
    )
    stats = STATES_RE.findall(output)
    depths = DEPTH_RE.findall(output)
    record = {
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
    return deterministic_record(record)


def build(*, image_ref: str | None = None, image_label: str | None = None) -> dict[str, Any]:
    converter = converter_module()
    base = converter.build(include_audit=False)
    corpus = TraceCorpus.model_validate(base)
    pinned_id, pinned_label = pinned_inputs()
    if image_ref is not None and image_ref != pinned_id:
        raise ValueError("requested image differs from pinned evidence")
    if image_label is not None and image_label != pinned_label:
        raise ValueError("requested image label differs from pinned evidence")
    with tempfile.TemporaryDirectory(prefix="tlabench-cactus-replay-") as raw:
        work = Path(raw) / "model"
        shutil.copytree(SOURCE.parent, work)
        (work / SOURCE.name).unlink()
        (work / "Solution.tla").write_bytes(exact_solution())
        records: dict[str, dict[str, Any]] = {}
        with exclusive_host_probe_lock():
            for item in corpus.witnesses:
                record = replay_one(work, item, pinned_id)
                records[item.witness_id] = record
    failed = sorted(name for name, record in records.items() if not record["validated"])
    audit = {
        "schema_version": "1.0",
        "artifact_kind": "exact_source_projected_trace_replay_audit",
        "task_id": TASK_ID,
        "inputs": {
            "source_sha256": sha256(SOURCE),
            "semantic_small_config_sha256": sha256(CONFIG),
            "exact_source_identity_sha256": sha256(IDENTITY),
            "finite_evaluation_dossier_sha256": sha256(DOSSIER),
            "positive_trace_basis_sha256": sha256(POSITIVE),
            "negative_trace_basis_sha256": sha256(NEGATIVE),
        },
        "execution": {
            "docker_image": pinned_label,
            "docker_image_id": pinned_id,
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
        image_ref=previous.get("execution", {}).get("docker_image_id") if previous else None,
        image_label=previous.get("execution", {}).get("docker_image") if previous else None,
    )
    if args.check:
        if not AUDIT.is_file() or AUDIT.read_bytes() != content:
            raise SystemExit(f"stale replay audit: {AUDIT.relative_to(ROOT)}")
    else:
        AUDIT.write_bytes(content)
    converter = converter_module()
    corpus_content = converter.rendered(include_audit=True)
    if args.check:
        if not CORPUS.is_file() or CORPUS.read_bytes() != corpus_content:
            raise SystemExit(f"stale trace corpus: {CORPUS.relative_to(ROOT)}")
    else:
        CORPUS.write_bytes(corpus_content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
