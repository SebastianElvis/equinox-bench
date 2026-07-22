#!/usr/bin/env python3
"""Audit source-backed cigarette-smokers properties and config bindings."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402


TASK_ID = "cigarette-smokers-synchronization"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SOURCE_DIR = PACKAGE / "upstream/specifications/CigaretteSmokers"
CHECKER = SOURCE_DIR / "APCigaretteSmokers.tla"
PROTOCOL = SOURCE_DIR / "CigaretteSmokers.tla"
CHECKER_CONFIG = SOURCE_DIR / "APCigaretteSmokers.cfg"
DIRECT_CONFIG = SOURCE_DIR / "CigaretteSmokers.cfg"
IDENTITY = ROOT / "registry/declared-surface-cigarette-smokers-exact-config-v1.json"
OUTPUT = PACKAGE / "candidate-property-robustness-audit.json"
IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
UPSTREAM_COMMIT = "47b0e2cc0268836b89f5ce451f38e5df5f1cf773"
EXPECTED_HASHES = {
    CHECKER: "80d8f65ff08a20a3e6aae6c2bf1c44f9aa5ee3d3fe6f52af0f501ea139dda9c0",
    PROTOCOL: "c0dc0ebf3fef3e95be8f7173197f6798f4c2ada5e99aa34fcadc9f71bececa51",
    CHECKER_CONFIG: "e2c79167e24cbfd383f4f499a7f104c31e5f18ae10b0727b51e5ae11320a9c83",
    DIRECT_CONFIG: "1d3b7af9618a5ed95a4a27562827259196706c3ec5e2976f3a171938757ac3f8",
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


def immutable_url(path: Path) -> str:
    upstream = path.relative_to(PACKAGE / "upstream").as_posix()
    return f"https://github.com/tlaplus/Examples/blob/{UPSTREAM_COMMIT}/{upstream}"


def config_directives(text: str) -> tuple[list[str], list[str], list[str]]:
    specifications: list[str] = []
    invariants: list[str] = []
    properties: list[str] = []
    active: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("\\*"):
            continue
        match = re.match(r"^(SPECIFICATION|INVARIANTS?|PROPERTY)\b(.*)$", line)
        if match:
            active, remainder = match.groups()
            names = remainder.split()
        elif active in {"INVARIANT", "INVARIANTS", "PROPERTY"} and not re.match(
            r"^(CONSTANTS?|CHECK_DEADLOCK)\b", line
        ):
            names = line.split()
        else:
            active = None
            continue
        if active == "SPECIFICATION":
            specifications.extend(names)
            active = None
        elif active in {"INVARIANT", "INVARIANTS"}:
            invariants.extend(names)
        else:
            properties.extend(names)
    return specifications, invariants, properties


def validate_sources() -> dict[str, Any]:
    for path, expected in EXPECTED_HASHES.items():
        if sha256(path) != expected:
            raise ValueError(f"pinned upstream hash differs: {path.name}")
    protocol = PROTOCOL.read_text(encoding="utf-8")
    if protocol.count("FairSpec == Spec /\\ WF_vars(Next)") != 1:
        raise ValueError("source FairSpec definition differs")
    if re.findall(r"(?m)^PROPERTY\b", protocol):
        raise ValueError("protocol unexpectedly contains a config PROPERTY directive")
    definitions = set(re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\s*==", protocol))
    if not {"TypeOK", "AtMostOne", "Spec", "FairSpec"}.issubset(definitions):
        raise ValueError("source property/operator surface differs")
    configs = {}
    for name, path in (("checker", CHECKER_CONFIG), ("direct", DIRECT_CONFIG)):
        text = path.read_text(encoding="utf-8")
        specification, invariants, properties = config_directives(text)
        if specification != ["Spec"] or invariants != ["TypeOK", "AtMostOne"] or properties:
            raise ValueError(f"{name} config property directives differ")
        configs[name] = {
            "path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path),
            "immutable_url": immutable_url(path), "specification": "Spec",
            "invariants": invariants, "properties": properties,
        }
    return {
        "checker_module": {"path": CHECKER.relative_to(ROOT).as_posix(), "sha256": sha256(CHECKER),
                           "immutable_url": immutable_url(CHECKER)},
        "protocol_module": {"path": PROTOCOL.relative_to(ROOT).as_posix(), "sha256": sha256(PROTOCOL),
                            "immutable_url": immutable_url(PROTOCOL)},
        "configs": configs,
        "pinned_upstream_config_inventory": [
            {"path": "specifications/CigaretteSmokers/APCigaretteSmokers.cfg",
             "git_blob": "9aae159347213195cfb5904500bf8d19e06e0f27"},
            {"path": "specifications/CigaretteSmokers/CigaretteSmokers.cfg",
             "git_blob": "b568ea646d7e4d886fa76da685c82a357f2949c7"},
        ],
        "fairness": {
            "base_specification": "Spec", "fair_specification": "FairSpec",
            "exact_added_term": "WF_vars(Next)",
            "configured_by_upstream": False,
            "source_temporal_property_for_discrimination": None,
        },
    }


def exact_candidate() -> bytes:
    source = CHECKER.read_bytes()
    matches = list(re.finditer(rb"(?m)^-+ MODULE APCigaretteSmokers -+$", source))
    if len(matches) != 1:
        raise ValueError("checker module header is not unique")
    match = matches[0]
    candidate = source[:match.start()] + match.group(0).replace(
        b"APCigaretteSmokers", b"Solution", 1
    ) + source[match.end():]
    tasks = load_json(IDENTITY).get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact identity must contain one task")
    task = tasks[0]
    if (
        task.get("task_id") != TASK_ID or task.get("classification") != "pass"
        or task.get("semantic_pass") is not True or task.get("source_sha256") != sha256(CHECKER)
        or task.get("header_rename", {}).get("candidate_sha256") != sha256_bytes(candidate)
    ):
        raise ValueError("exact candidate identity differs")
    return candidate


def pinned_image() -> dict[str, str]:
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
    return {"docker_image_id": IMAGE_ID, "tla_tools_sha256": jar,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION}


def run_tlc(work: Path, *, module: str, config: str, role: str) -> dict[str, Any]:
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8", "--memory", "16g",
        "-v", f"{work}:/model", "-w", "/model", "--entrypoint", "java", IMAGE_ID,
        "-Xmx12g", "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-fp", "0", "-seed", "20260722", "-config", config, module,
    ]
    run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
    output = run.stdout + "\n" + run.stderr
    stats, depths = STATS_RE.findall(output), DEPTH_RE.findall(output)
    forbidden = ("Invariant ", "Temporal properties were violated", "Deadlock reached")
    if run.returncode != 0 or not stats or not depths or any(marker in output for marker in forbidden):
        raise ValueError(f"TLC did not pass exact source properties for {role}: exit {run.returncode}")
    record = {
        "role": role, "module": module, "config": config, "verdict": "pass_exhausted",
        "exit_code": run.returncode, "states_generated": int(stats[-1][0]),
        "distinct_states": int(stats[-1][1]), "depth": int(depths[-1]),
    }
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {**record, "result_digest": "sha256:" + hashlib.sha256(encoded).hexdigest()}


def build() -> dict[str, Any]:
    sources, image = validate_sources(), pinned_image()
    with tempfile.TemporaryDirectory(prefix="cigarette-smokers-properties-") as raw:
        work = Path(raw)
        shutil.copy2(PROTOCOL, work / PROTOCOL.name)
        shutil.copy2(CHECKER_CONFIG, work / CHECKER_CONFIG.name)
        shutil.copy2(DIRECT_CONFIG, work / DIRECT_CONFIG.name)
        (work / "Solution.tla").write_bytes(exact_candidate())
        with exclusive_host_probe_lock():
            candidate_checker = run_tlc(
                work, module="Solution", config=CHECKER_CONFIG.name, role="candidate_checker_binding"
            )
            candidate_direct = run_tlc(
                work, module="Solution", config=DIRECT_CONFIG.name, role="candidate_direct_binding"
            )
            source_direct = run_tlc(
                work, module="CigaretteSmokers", config=DIRECT_CONFIG.name, role="source_direct_binding"
            )
    runs = [candidate_checker, candidate_direct, source_direct]
    count_fields = ("states_generated", "distinct_states", "depth")
    same_counts = all(record[field] == runs[0][field] for record in runs for field in count_fields)
    if not same_counts or tuple(runs[0][field] for field in count_fields) != (15, 6, 2):
        raise ValueError("source-authored config bindings do not preserve exact graph counts")
    return {
        "schema_version": "1.0", "artifact_kind": "exact_source_candidate_property_robustness_audit",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "inputs": {**sources, "identity": {"path": IDENTITY.relative_to(ROOT).as_posix(),
                                             "sha256": sha256(IDENTITY)}},
        "execution": {**image, "network": "none", "workers": 1, "max_heap_gib": 12,
                      "timeout_seconds_per_run": 120, "seed": 20260722, "fp_index": 0},
        "configured_safety": {
            "invariants": ["TypeOK", "AtMostOne"], "runs": runs,
            "all_passed": True, "all_counts_identical": same_counts,
        },
        "source_authored_controls": {
            "total_configs": 2, "negative_control_configs": 0,
            "mutant_controls": 0,
        },
        "robustness": {
            "same_scope_source_authored_config_bindings": 2,
            "checker_substitution_binding_passed": True,
            "direct_constant_binding_passed": True,
            "all_counts_identical": same_counts,
            "alternate_upstream_finite_scope_available": False,
        },
        "limitations": {
            "retained_source_authored_mutants": 0, "required_retained_mutants": 12,
            "mutant_gate_complete": False,
            "upstream_config_selects_fair_spec": False,
            "upstream_temporal_property_available": False,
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
            raise SystemExit(f"stale cigarette-smokers property audit: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
