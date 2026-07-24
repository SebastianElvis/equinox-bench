#!/usr/bin/env python3
"""Replay exact nullary-action traces against a pinned header-only candidate."""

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

from tla_agent_bench.task_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.traces import (  # noqa: E402
    TraceCorpus, TraceWitness, generate_trace_config, generate_trace_monitor, trace_module_name,
)


IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
STATES_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path}")
    return value


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML mapping: {path}")
    return value


def converter_module():
    path = ROOT / "src/tla_dataset_curator/evidence/build_exact_nullary_trace_corpus.py"
    spec = importlib.util.spec_from_file_location("exact_nullary_converter", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def task_paths(task_id: str, identity: Path) -> dict[str, Path]:
    package = ROOT / "dataset" / "tasks" / task_id
    return {
        "package": package, "identity": identity,
        "contract": package / "analysis/semantic-validation/contract.yaml",
        "config": package / "analysis/semantic-validation/config.cfg",
        "dossier": package / "finite-evaluation-dossier.yaml",
        "positive": package / "projected-trace-basis.json",
        "negative": package / "negative-trace-basis.json",
        "corpus": package / "trace-corpus.yaml",
        "audit": package / "trace-replay-audit.json",
    }


def exact_identity(task_id: str, identity_path: Path) -> tuple[dict[str, Any], Path, bytes]:
    report = load_json(identity_path)
    if report.get("diagnostic_only") is not True or report.get("official_pass", "missing") is not None:
        raise ValueError("exact identity is not diagnostic-only")
    tasks = report.get("tasks")
    matches = [item for item in tasks or [] if item.get("task_id") == task_id]
    if len(matches) != 1:
        raise ValueError("exact identity does not contain exactly this task")
    task = matches[0]
    if task.get("classification") != "pass" or task.get("semantic_pass") is not True:
        raise ValueError("exact identity did not pass")
    source_raw = task.get("source_path")
    if not isinstance(source_raw, str):
        raise ValueError("exact identity source path is absent")
    source = ROOT / source_raw
    if not source.is_file() or sha256(source) != task.get("source_sha256"):
        raise ValueError("exact identity source hash differs")
    rename = task.get("header_rename", {})
    before, after = rename.get("from"), rename.get("to")
    if after != "Solution" or not isinstance(before, str) or rename.get("reversible_header_only") is not True:
        raise ValueError("exact identity header rename differs")
    content = source.read_bytes()
    pattern = re.compile(rb"(?m)^-+\s+MODULE\s+" + re.escape(before.encode()) + rb"\s+-+$")
    matches = list(pattern.finditer(content))
    if len(matches) != 1:
        raise ValueError("source module header is not unique")
    match = matches[0]
    candidate = content[:match.start()] + match.group(0).replace(before.encode(), b"Solution", 1) + content[match.end():]
    if (
        rename.get("source_sha256") != sha256(source)
        or rename.get("candidate_sha256") != sha256_bytes(candidate)
        or rename.get("byte_start") != match.start() + match.group(0).index(before.encode())
    ):
        raise ValueError("header-only candidate digest or offset differs")
    return task, source, candidate


def validate_inputs(task_id: str, identity_path: Path) -> dict[str, Any]:
    paths = task_paths(task_id, identity_path)
    task, source, candidate = exact_identity(task_id, identity_path)
    contract, dossier = load_yaml(paths["contract"]), load_yaml(paths["dossier"])
    if contract.get("oracle_module") != task.get("header_rename", {}).get("from"):
        raise ValueError("semantic contract oracle module differs")
    if (
        dossier.get("task_id") != task_id
        or dossier.get("finite_scope", {}).get("config_text_sha256") != sha256(paths["config"])
        or dossier.get("finite_scope", {}).get("source_config_sha256") != task.get("config_sha256")
        or dossier.get("claims", {}).get("bounded_bidirectional_equivalence") is not True
        or dossier.get("claims", {}).get("official_benchmark_pass", "missing") is not None
    ):
        raise ValueError("finite dossier or exact scope differs")
    positive = load_json(paths["positive"])
    if positive.get("task_id") != task_id:
        raise ValueError("positive trace task differs")
    source_modules = positive.get("provenance", {}).get("source_modules")
    if not isinstance(source_modules, list) or not source_modules:
        raise ValueError("trace source-module closure is absent")
    module_paths = []
    for item in source_modules:
        path = ROOT / str(item.get("path"))
        if not path.is_file() or sha256(path) != item.get("sha256"):
            raise ValueError("trace source-module hash differs")
        module_paths.append(path)
    if source not in module_paths:
        raise ValueError("exact identity root is absent from trace module closure")
    inspected = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if inspected != IMAGE_ID:
        raise ValueError("Docker image ID differs")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum",
         IMAGE_ID, "/opt/tla/tla2tools.jar"], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.split()[0]
    if jar != TLAPLUS_TOOLS_SHA256:
        raise ValueError("TLA+ Tools JAR differs")
    return {"paths": paths, "identity_task": task, "source": source, "candidate": candidate,
            "module_paths": module_paths, "basis_toolchain": positive["provenance"].get("toolchain", {})}


def deterministic_record(record: dict[str, Any]) -> dict[str, Any]:
    content = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {**record, "result_digest": "sha256:" + hashlib.sha256(content).hexdigest()}


def replay_one(work: Path, config_source: Path, witness: TraceWitness) -> dict[str, Any]:
    name = trace_module_name(witness.witness_id)
    module, config = work / f"{name}.tla", work / f"{name}.cfg"
    module.write_text(generate_trace_monitor(name, list(witness.steps[0].pre), witness), encoding="utf-8")
    config.write_text(generate_trace_config(config_source, witness), encoding="utf-8")
    cidfile = work / f"{name}.cid"
    command = [
        "docker", "run", "--rm", "--cidfile", str(cidfile), "--network", "none",
        "--cpus", "8", "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
        "--entrypoint", "java", IMAGE_ID, "-Xmx12g", "-cp", "/opt/tla/tla2tools.jar",
        "tlc2.TLC", "-cleanup", "-workers", "1", "-deadlock", "-config", config.name, module.stem,
    ]
    try:
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        output, timed_out = run.stdout + "\n" + run.stderr, False
    except subprocess.TimeoutExpired as error:
        run, timed_out = None, True
        output = (error.stdout or "") + "\n" + (error.stderr or "")
        if cidfile.is_file():
            subprocess.run(["docker", "rm", "-f", cidfile.read_text().strip()], capture_output=True)
    completed = run is not None and run.returncode == 12 and "Invariant TraceNotCompleted is violated" in output
    validated = not timed_out and (completed if witness.kind == "positive" else run is not None and run.returncode == 0)
    stats, depths = STATES_RE.findall(output), DEPTH_RE.findall(output)
    return deterministic_record({
        "witness_id": witness.witness_id, "kind": witness.kind, "validated": validated,
        "trace_completed": completed, "exit_code": None if run is None else run.returncode,
        "timed_out": timed_out, "states_generated": int(stats[-1][0]) if stats else None,
        "distinct_states": int(stats[-1][1]) if stats else None,
        "depth": int(depths[-1]) if depths else None,
    })


def build(task_id: str, identity_path: Path, *, expected_image: str | None = None) -> dict[str, Any]:
    inputs = validate_inputs(task_id, identity_path)
    paths = inputs["paths"]
    if expected_image is not None and expected_image != IMAGE_ID:
        raise ValueError("existing replay audit image differs")
    converter = converter_module()
    corpus = TraceCorpus.model_validate(converter.build(task_id, include_audit=False))
    with tempfile.TemporaryDirectory(prefix=f"{task_id}-nullary-replay-") as raw:
        work = Path(raw)
        seen = set()
        for module_path in inputs["module_paths"]:
            if module_path == inputs["source"]:
                continue
            if module_path.name in seen:
                raise ValueError("source module closure has duplicate basenames")
            seen.add(module_path.name)
            shutil.copy2(module_path, work / module_path.name)
        (work / "Solution.tla").write_bytes(inputs["candidate"])
        records: dict[str, dict[str, Any]] = {}
        with exclusive_host_probe_lock():
            for witness in corpus.witnesses:
                records[witness.witness_id] = replay_one(work, paths["config"], witness)
    failed = sorted(name for name, record in records.items() if not record["validated"])
    audit = {
        "schema_version": "1.0", "artifact_kind": "exact_source_projected_trace_replay_audit",
        "task_id": task_id, "diagnostic_only": True, "official_pass": None,
        "inputs": {
            "exact_source_identity": {"path": identity_path.relative_to(ROOT).as_posix(),
                                      "sha256": sha256(identity_path)},
            "source": {"path": inputs["source"].relative_to(ROOT).as_posix(),
                       "sha256": sha256(inputs["source"])},
            "source_modules": [{"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}
                               for path in inputs["module_paths"]],
            "semantic_contract_sha256": sha256(paths["contract"]),
            "semantic_small_config_sha256": sha256(paths["config"]),
            "finite_evaluation_dossier_sha256": sha256(paths["dossier"]),
            "positive_trace_basis_sha256": sha256(paths["positive"]),
            "negative_trace_basis_sha256": sha256(paths["negative"]),
            "basis_toolchain": inputs["basis_toolchain"],
        },
        "exact_candidate": {
            "module": "Solution",
            "sha256": sha256_bytes(inputs["candidate"]),
            "transformation": "unique reversible module-header rename only",
            "source_module": inputs["identity_task"]["header_rename"]["from"],
            "header_byte_start": inputs["identity_task"]["header_rename"]["byte_start"],
        },
        "execution": {
            "docker_image": IMAGE_ID, "docker_image_id": IMAGE_ID, "network": "none",
            "cpus": 8, "memory_gib": 16, "workers": 1, "max_heap_gib": 12,
            "timeout_seconds_per_trace": 120,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION, "tla_tools_sha256": TLAPLUS_TOOLS_SHA256,
        },
        "summary": {
            "traces": len(records), "positive": sum(item.kind == "positive" for item in corpus.witnesses),
            "negative": sum(item.kind == "negative" for item in corpus.witnesses),
            "validated": len(records) - len(failed), "failed": failed,
        },
        "records": records,
        "claims": {"official_pass": None},
    }
    if failed:
        raise ValueError("trace replay failed: " + ", ".join(failed))
    return audit


def rendered(task_id: str, identity_path: Path, **kwargs: Any) -> bytes:
    return (json.dumps(build(task_id, identity_path, **kwargs), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--identity", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    identity = args.identity if args.identity.is_absolute() else ROOT / args.identity
    paths = task_paths(args.task_id, identity)
    prior = load_json(paths["audit"]) if args.check and paths["audit"].is_file() else None
    content = rendered(
        args.task_id, identity,
        expected_image=prior.get("execution", {}).get("docker_image_id") if prior else None,
    )
    if args.check:
        if not paths["audit"].is_file() or paths["audit"].read_bytes() != content:
            raise SystemExit(f"stale exact nullary replay audit: {paths['audit'].relative_to(ROOT)}")
    else:
        paths["audit"].write_bytes(content)
    corpus = converter_module().rendered(args.task_id, include_audit=True)
    if args.check:
        if not paths["corpus"].is_file() or paths["corpus"].read_bytes() != corpus:
            raise SystemExit(f"stale exact nullary trace corpus: {paths['corpus'].relative_to(ROOT)}")
    else:
        paths["corpus"].write_bytes(corpus)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
