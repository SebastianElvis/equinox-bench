#!/usr/bin/env python3
"""Replay KAME orphan-chain witnesses against the exact source candidate."""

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

from tla_agent_bench.task_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.traces import (  # noqa: E402
    TraceCorpus, TraceWitness, generate_trace_config, generate_trace_monitor, trace_module_name,
)


TASK_ID = "kame-separate-counts-orphan-chain"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
CORPUS = PACKAGE / "trace-corpus.yaml"
AUDIT = PACKAGE / "trace-replay-audit.json"
SOURCE = PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
IDENTITY = PACKAGE / "analysis/semantic-validation/identity.yaml"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
IMAGE_ID = "sha256:63ec3d7da86974f6637a55bc2d79dc583123bb11b20437b6ee5ddad221b7b03e"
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
    path = ROOT / "src/tla_dataset_curator/evidence/build_kame_orphan_chain_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("kame_trace_converter", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def identity_task() -> dict[str, Any]:
    tasks = load_json(IDENTITY).get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1 or tasks[0].get("task_id") != TASK_ID:
        raise ValueError("exact identity does not contain exactly this task")
    task = tasks[0]
    if task.get("classification") != "pass" or task.get("semantic_pass") is not True:
        raise ValueError("exact identity did not pass")
    if task.get("source_sha256") != sha256(SOURCE):
        raise ValueError("exact identity source hash differs")
    return task


def pinned_inputs() -> tuple[str, str]:
    identity_task()
    dossier = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    if dossier.get("finite_scope", {}).get("config_text_sha256") != sha256(CONFIG):
        raise ValueError("finite dossier config hash differs")
    if (
        dossier.get("records", {}).get("identity_report", {}).get("sha256")
        != sha256(IDENTITY)
    ):
        raise ValueError("finite dossier identity hash differs")
    tool = load_json(POSITIVE).get("provenance", {}).get("toolchain", {})
    if tool.get("docker_image_id") != IMAGE_ID:
        raise ValueError("trace basis Docker image differs")
    inspected = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if inspected != IMAGE_ID:
        raise ValueError("Docker resolved a different image ID")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum",
         IMAGE_ID, "/opt/tla/tla2tools.jar"], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("pinned TLA+ Tools JAR differs")
    return IMAGE_ID, str(tool.get("docker_image"))


def exact_solution() -> bytes:
    source = SOURCE.read_bytes()
    pattern = rb"(?m)^-+ MODULE OrphanChain_pathB -+$"
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError("source module header is not unique")
    match = matches[0]
    candidate = source[:match.start()] + match.group(0).replace(
        b"OrphanChain_pathB", b"Solution", 1
    ) + source[match.end():]
    if hashlib.sha256(candidate).hexdigest() != identity_task()["header_rename"]["candidate_sha256"]:
        raise ValueError("header-only candidate hash differs")
    return candidate


def deterministic_record(record: dict[str, Any]) -> dict[str, Any]:
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {**record, "result_digest": "sha256:" + hashlib.sha256(encoded).hexdigest()}


def replay_one(work: Path, witness: TraceWitness, image_id: str) -> dict[str, Any]:
    name = trace_module_name(witness.witness_id)
    module, config = work / f"{name}.tla", work / f"{name}.cfg"
    monitor = generate_trace_monitor(name, list(witness.steps[0].pre), witness)
    marker = "EXTENDS Solution, Naturals"
    if monitor.count(marker) != 1:
        raise ValueError("generated monitor EXTENDS marker differs")
    module.write_text(monitor.replace(marker, marker + ", TLC", 1), encoding="utf-8")
    config.write_text(generate_trace_config(CONFIG, witness), encoding="utf-8")
    cidfile = work / f"{name}.cid"
    command = [
        "docker", "run", "--rm", "--cidfile", str(cidfile), "--network", "none",
        "--cpus", "8", "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
        "--entrypoint", "java", image_id, "-Xmx12g", "-cp", "/opt/tla/tla2tools.jar",
        "tlc2.TLC", "-cleanup", "-workers", "1", "-deadlock", "-config", config.name, module.stem,
    ]
    try:
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        timed_out = False
        output = run.stdout + "\n" + run.stderr
    except subprocess.TimeoutExpired as error:
        run, timed_out = None, True
        output = (error.stdout or "") + "\n" + (error.stderr or "")
        if cidfile.is_file():
            subprocess.run(["docker", "rm", "-f", cidfile.read_text().strip()], capture_output=True)
    completed = run is not None and run.returncode == 12 and "Invariant TraceNotCompleted is violated" in output
    validated = not timed_out and (completed if witness.kind == "positive" else run is not None and run.returncode == 0)
    stats, depths = STATES_RE.findall(output), DEPTH_RE.findall(output)
    record = {
        "witness_id": witness.witness_id, "kind": witness.kind, "validated": validated,
        "trace_completed": completed, "exit_code": None if run is None else run.returncode,
        "timed_out": timed_out, "states_generated": int(stats[-1][0]) if stats else None,
        "distinct_states": int(stats[-1][1]) if stats else None,
        "depth": int(depths[-1]) if depths else None,
    }
    if not validated:
        record["diagnostic_output_tail"] = output[-2000:]
    return deterministic_record(record)


def build(*, image_ref: str | None = None, image_label: str | None = None) -> dict[str, Any]:
    corpus = TraceCorpus.model_validate(converter_module().build(include_audit=False))
    pinned_id, pinned_label = pinned_inputs()
    if image_ref is not None and image_ref != pinned_id:
        raise ValueError("requested image differs from pinned evidence")
    if image_label is not None and image_label != pinned_label:
        raise ValueError("requested image label differs from pinned evidence")
    with tempfile.TemporaryDirectory(prefix="kame-orphan-chain-replay-") as raw:
        work = Path(raw)
        (work / "Solution.tla").write_bytes(exact_solution())
        records: dict[str, dict[str, Any]] = {}
        with exclusive_host_probe_lock():
            for witness in corpus.witnesses:
                records[witness.witness_id] = replay_one(work, witness, pinned_id)
    failed = sorted(name for name, record in records.items() if not record["validated"])
    audit = {
        "schema_version": "1.0", "artifact_kind": "exact_source_projected_trace_replay_audit",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "inputs": {
            "source_sha256": sha256(SOURCE), "semantic_small_config_sha256": sha256(CONFIG),
            "exact_source_identity_sha256": sha256(IDENTITY),
            "finite_evaluation_dossier_sha256": sha256(DOSSIER),
            "positive_trace_basis_sha256": sha256(POSITIVE),
            "negative_trace_basis_sha256": sha256(NEGATIVE),
        },
        "execution": {
            "docker_image": pinned_label, "docker_image_id": pinned_id, "network": "none",
            "workers": 1, "max_heap_gib": 12, "timeout_seconds_per_trace": 120,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION, "tla_tools_sha256": TLAPLUS_TOOLS_SHA256,
        },
        "summary": {
            "traces": len(records), "positive": sum(x.kind == "positive" for x in corpus.witnesses),
            "negative": sum(x.kind == "negative" for x in corpus.witnesses),
            "validated": len(records) - len(failed), "failed": failed,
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
            raise SystemExit(f"stale trace replay audit: {AUDIT.relative_to(ROOT)}")
    else:
        AUDIT.write_bytes(content)
    corpus = converter_module().rendered(include_audit=True)
    if args.check:
        if not CORPUS.is_file() or CORPUS.read_bytes() != corpus:
            raise SystemExit(f"stale trace corpus: {CORPUS.relative_to(ROOT)}")
    else:
        CORPUS.write_bytes(corpus)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
