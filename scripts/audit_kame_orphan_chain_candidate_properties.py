#!/usr/bin/env python3
"""Audit exact KAME properties and source-authored controls without new semantics."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from itertools import permutations
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.task_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402


TASK_ID = "kame-separate-counts-orphan-chain"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB.tla"
IDENTITY = PACKAGE / "exact-source-identity.json"
OUTPUT = PACKAGE / "candidate-property-robustness-audit.json"
IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
UPSTREAM_COMMIT = "0cd6abf5a65baa5d99267e6cb7b268e0a120dccc"
CONFIGS = {
    "safety": (
        PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB_mc.cfg",
        "8654fac2bec74624b8dcf6988cf3b1e5837ba918c168580cf4964c185127f234",
    ),
    "liveness": (
        PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB_live_mc.cfg",
        "18d6daa4f983e7e44ce5cedb064df3dd8bbd6a7bf8ca8c483c0abb74bd1bd323",
    ),
    "unsafe_live_removal": (
        PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB_liveremoval_mc.cfg",
        "92abbf3948e8bf0bf3f6348350f13d63e0d14dc411869d257dc65d169c2c9c89",
    ),
}
STATS_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found")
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


def exact_candidate() -> bytes:
    source = SOURCE.read_bytes()
    match = re.search(rb"(?m)^-+ MODULE OrphanChain_pathB -+$", source)
    if match is None or len(re.findall(rb"(?m)^-+ MODULE OrphanChain_pathB -+$", source)) != 1:
        raise ValueError("source module header is not unique")
    candidate = source[:match.start()] + match.group(0).replace(
        b"OrphanChain_pathB", b"Solution", 1
    ) + source[match.end():]
    tasks = load_json(IDENTITY).get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact identity must contain one task")
    task = tasks[0]
    if (
        task.get("task_id") != TASK_ID or task.get("classification") != "pass"
        or task.get("semantic_pass") is not True or task.get("source_sha256") != sha256(SOURCE)
        or task.get("header_rename", {}).get("candidate_sha256") != sha256_bytes(candidate)
    ):
        raise ValueError("exact candidate identity differs")
    return candidate


def validate_source_configs() -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    expected_directives = {
        "safety": ("Spec", [], [
            "TypeOK", "Inv_NoBadRelease", "Inv_NonEmptyHasRef", "Inv_NoDanglingNext",
            "Inv_HeadAlive", "Inv_ReleasedNoRefs", "Inv_Acyclic",
        ]),
        "liveness": ("SpecLive", ["Liveness"], ["TypeOK", "Inv_NoBadRelease", "Inv_NonEmptyHasRef"]),
        "unsafe_live_removal": ("Spec", [], ["TypeOK", "Inv_NoBadRelease"]),
    }
    for name, (path, expected_hash) in CONFIGS.items():
        if sha256(path) != expected_hash:
            raise ValueError(f"{name} upstream config hash differs")
        text = path.read_text(encoding="utf-8")
        spec = re.findall(r"(?m)^SPECIFICATION\s+(\w+)\s*$", text)
        properties = re.findall(r"(?m)^PROPERTY\s+(\w+)\s*$", text)
        invariant_block = re.search(r"(?ms)^INVARIANTS\s*\n(?P<body>(?:\s+\w+\s*\n?)+)$", text)
        invariants = re.findall(r"(?m)^\s+(\w+)\s*$", invariant_block.group("body")) if invariant_block else []
        expected_spec, expected_properties, expected_invariants = expected_directives[name]
        if spec != [expected_spec] or properties != expected_properties or invariants != expected_invariants:
            raise ValueError(f"{name} source property directives differ")
        records[name] = {
            "path": path.relative_to(ROOT).as_posix(), "sha256": expected_hash,
            "immutable_url": (
                "https://github.com/northriv/KAME/blob/" + UPSTREAM_COMMIT + "/"
                + path.relative_to(PACKAGE / "upstream").as_posix()
            ),
            "specification": expected_spec, "properties": expected_properties,
            "invariants": expected_invariants,
        }
    return records


def pinned_image() -> dict[str, str]:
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
    return {"docker_image_id": IMAGE_ID, "tla_tools_sha256": jar,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION}


def run_tlc(work: Path, config_name: str, *, expected: str) -> dict[str, Any]:
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8", "--memory", "16g",
        "-v", f"{work}:/model", "-w", "/model", "--entrypoint", "java", IMAGE_ID,
        "-Xmx12g", "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-fp", "0", "-seed", "20260722", "-config", config_name, "Solution",
    ]
    run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
    output = run.stdout + "\n" + run.stderr
    stats, depths = STATS_RE.findall(output), DEPTH_RE.findall(output)
    invariant = re.search(r"Invariant (\w+) is violated", output)
    temporal_failure = "Temporal properties were violated" in output
    if expected == "pass":
        validated = run.returncode == 0 and bool(stats) and bool(depths) and not temporal_failure
        verdict = "pass_exhausted" if validated else "unexpected_failure"
    else:
        validated = run.returncode == 12 and invariant is not None and invariant.group(1) == "Inv_NoBadRelease"
        verdict = "expected_invariant_counterexample" if validated else "missing_expected_counterexample"
    if not validated:
        raise ValueError(f"TLC property verdict differs for {config_name}: exit {run.returncode}")
    record = {
        "configuration": config_name,
        "expected_outcome": expected,
        "verdict": verdict, "exit_code": run.returncode,
        "states_generated": int(stats[-1][0]) if stats else None,
        "distinct_states": int(stats[-1][1]) if stats else None,
        "depth": int(depths[-1]) if depths else None,
        "violated_invariant": invariant.group(1) if invariant else None,
        "temporal_violation": temporal_failure,
    }
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {**record, "result_digest": "sha256:" + hashlib.sha256(encoded).hexdigest()}


def permuted_config(content: str, permutation: tuple[str, str, str]) -> str:
    assignments = dict(zip(("N1", "N2", "N3"), permutation, strict=True))
    result = content
    for constant, value in assignments.items():
        result, count = re.subn(rf"(?m)^(\s*{constant}\s*=\s*)n[123]\s*$", rf"\g<1>{value}", result)
        if count != 1:
            raise ValueError(f"cannot permute exact assignment for {constant}")
    return result


def build() -> dict[str, Any]:
    configs, image = validate_source_configs(), pinned_image()
    with tempfile.TemporaryDirectory(prefix="kame-orphan-properties-") as raw:
        work = Path(raw)
        (work / "Solution.tla").write_bytes(exact_candidate())
        results = {}
        with exclusive_host_probe_lock():
            for name, (path, _) in CONFIGS.items():
                target = work / path.name
                target.write_bytes(path.read_bytes())
                results[name] = run_tlc(
                    work, target.name, expected="counterexample" if name == "unsafe_live_removal" else "pass"
                )
            safety_text = CONFIGS["safety"][0].read_text(encoding="utf-8")
            permutation_results = []
            for index, permutation in enumerate(permutations(("n1", "n2", "n3")), start=1):
                name = f"permutation-{index}.cfg"
                (work / name).write_text(permuted_config(safety_text, permutation), encoding="utf-8")
                permutation_results.append({
                    "assignment": dict(zip(("N1", "N2", "N3"), permutation, strict=True)),
                    "result": run_tlc(work, name, expected="pass"),
                })
    base = results["safety"]
    isomorphic = all(
        item["result"][field] == base[field]
        for item in permutation_results for field in ("states_generated", "distinct_states", "depth")
    )
    if not isomorphic:
        raise ValueError("node permutation changed exact finite graph counts")
    return {
        "schema_version": "1.0", "artifact_kind": "exact_source_candidate_property_robustness_audit",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "inputs": {
            "source": {"path": SOURCE.relative_to(ROOT).as_posix(), "sha256": sha256(SOURCE)},
            "identity": {"path": IDENTITY.relative_to(ROOT).as_posix(), "sha256": sha256(IDENTITY)},
            "upstream_configs": configs,
        },
        "execution": {**image, "network": "none", "workers": 1, "max_heap_gib": 12,
                      "timeout_seconds_per_run": 120, "seed": 20260722, "fp_index": 0},
        "properties": results,
        "source_authored_negative_control": {
            "config": "unsafe_live_removal", "constant_change": {"AllowLiveRemoval": True},
            "expected_and_observed": "Inv_NoBadRelease counterexample",
            "counts_as_retained_mutant": True,
        },
        "robustness": {
            "kind": "abstract_node_model_value_permutation", "permutations": permutation_results,
            "tested_count": len(permutation_results), "all_passed_with_identical_counts": isomorphic,
            "alternate_upstream_finite_scope_available": False,
        },
        "limitations": {
            "retained_source_authored_mutants": 1,
            "required_retained_mutants": 12,
            "mutant_gate_complete": False,
            "fairness_negative_control_available_upstream": False,
            "fairness_discrimination_complete": False,
            "alternate_finite_scope_available_upstream": False,
            "robustness_gate_complete": False,
        },
        "claims": {"calibration_acceptance": None, "official_pass": None},
    }


def rendered() -> bytes:
    return (json.dumps(build(), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = rendered()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit(f"stale KAME property audit: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
