#!/usr/bin/env python3
"""Audit the exact VoteProof candidate under its pinned upstream properties."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth_eval import (  # noqa: E402
    TLAPLUS_TOOLS_SHA256,
    TLAPLUS_TOOLS_VERSION,
)
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.projected_trace_basis import (  # noqa: E402
    parse_dot_graph,
    project_graph,
)


TASK_ID = "byzantine-paxos-vote-proof"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
MANIFEST = PACKAGE / "breadth-task.yaml"
SOURCE = PACKAGE / "upstream/specifications/byzpaxos/VoteProof.tla"
CONFIG = PACKAGE / "upstream/specifications/byzpaxos/VoteProof.cfg"
CONTRACT = PACKAGE / "semantic-contract.yaml"
IDENTITY = PACKAGE / "exact-source-identity.json"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
OUTPUT = PACKAGE / "candidate-property-robustness-audit.json"
IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
SEED = 20260722
FP_INDEX = 0
MODULE_ROLES = {"root", "dependency", "external_dependency"}
INVARIANTS = ["TypeOK", "VInv1", "VInv2", "VInv3", "VInv4"]
PROPERTIES = ["Refines"]
STATES_RE = re.compile(
    r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue"
)
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def committed(path: Path) -> bytes:
    relative = path.relative_to(ROOT).as_posix()
    content = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    if path.is_symlink() or not path.is_file() or path.read_bytes() != content:
        raise ValueError(f"committed input has worktree drift: {relative}")
    return content


def mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a mapping")
    return value


def reference(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def inspect_toolchain() -> dict[str, Any]:
    image = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if image != IMAGE_ID:
        raise ValueError("Docker image ID differs")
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
    return {
        "docker_image": IMAGE_ID,
        "docker_image_id": image,
        "network": "none",
        "workers": 1,
        "seed": SEED,
        "fingerprint_polynomial_index": FP_INDEX,
        "tla_tools_version": TLAPLUS_TOOLS_VERSION,
        "tla_tools_sha256": jar,
    }


def validate_inputs() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    manifest = mapping(yaml.safe_load(committed(MANIFEST)), "manifest")
    contract = mapping(yaml.safe_load(committed(CONTRACT)), "contract")
    dossier = mapping(yaml.safe_load(committed(DOSSIER)), "dossier")
    identity = mapping(json.loads(committed(IDENTITY)), "identity")
    source = committed(SOURCE)
    config = committed(CONFIG).decode("utf-8")
    tasks = identity.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact identity must contain one task")
    task = mapping(tasks[0], "exact identity task")
    if (
        task.get("task_id") != TASK_ID
        or task.get("classification") != "pass"
        or task.get("semantic_pass") is not True
        or task.get("semantic_equivalence_assessed") is not True
        or task.get("official_pass", "missing") is not None
    ):
        raise ValueError("exact identity is not a diagnostic semantic pass")
    if task.get("source_sha256") != sha256_bytes(source):
        raise ValueError("exact identity source hash differs")
    if task.get("config_sha256") != sha256_bytes(config.encode()):
        raise ValueError("exact identity config hash differs")
    if contract != {
        "schema_version": "1.0",
        "oracle_module": "VoteProof",
        "candidate_module": "Solution",
        "constants": ["Acceptor", "Quorum", "Value"],
        "variables": ["maxBal", "votes"],
        "nullary_operator_overrides": {"Ballot": "{0, 1, 2}"},
        "init_operator": "Init",
        "next_operator": "Next",
        "allow_stuttering": True,
        "oracle_init_operator_path": ["Init"],
        "oracle_next_operator_path": ["Next"],
    }:
        raise ValueError("semantic contract differs from the exact promoted binding")
    expected_config = (
        "CONSTANTS\n"
        "  Value = {v1, v2}\n"
        "  Acceptor = {a1, a2, a3}\n"
        "  Quorum = {{a1, a2}, {a1, a3}, {a2, a3}, {a1, a2, a3}}\n"
        "  Ballot = {0, 1, 2}\n"
        "INVARIANTS TypeOK VInv1 VInv2 VInv3 VInv4\n"
        "PROPERTIES Refines\n"
        "SPECIFICATION Spec\n"
        "CHECK_DEADLOCK FALSE\n\n"
    )
    if config != expected_config:
        raise ValueError("upstream configured properties or scope differ")
    if dossier.get("task_id") != TASK_ID or dossier.get("claims") != {
        "bounded_bidirectional_equivalence": True,
        "unbounded_equivalence": False,
        "official_benchmark_pass": None,
    }:
        raise ValueError("finite dossier identity or claims differ")
    if dossier.get("evidence", {}).get("gold_report", {}).get("sha256") != sha256(
        IDENTITY
    ):
        raise ValueError("finite dossier does not pin the exact identity")
    return manifest, task, dossier


def exact_solution(task: dict[str, Any]) -> bytes:
    source = committed(SOURCE)
    matches = list(re.finditer(rb"(?m)^-+ MODULE VoteProof -+\s*$", source))
    if len(matches) != 1:
        raise ValueError("VoteProof module header is not unique")
    match = matches[0]
    candidate = (
        source[: match.start()]
        + match.group(0).replace(b"VoteProof", b"Solution", 1)
        + source[match.end() :]
    )
    expected = task.get("header_rename", {}).get("candidate_sha256")
    if sha256_bytes(candidate) != expected:
        raise ValueError("header-only exact candidate hash differs")
    return candidate


def copy_modules(work: Path, manifest: dict[str, Any]) -> None:
    copied: dict[str, str] = {}
    for item in manifest.get("local_files", []):
        local = item.get("local_path")
        if item.get("role") not in MODULE_ROLES or not isinstance(local, str):
            continue
        path = PurePosixPath(local)
        if path.is_absolute() or ".." in path.parts or path.suffix != ".tla":
            raise ValueError("manifest module path is unsafe")
        source = PACKAGE.joinpath(*path.parts)
        content = committed(source)
        digest = sha256_bytes(content)
        if digest != item.get("sha256"):
            raise ValueError(f"manifest module hash differs: {local}")
        previous = copied.get(path.name)
        if previous is not None and previous != digest:
            raise ValueError(f"ambiguous module filename: {path.name}")
        copied[path.name] = digest
        (work / path.name).write_bytes(content)


def graph_signature(graph: dict[str, Any]) -> dict[str, Any]:
    return {
        "states": sorted(
            (item["state_id"], tuple(sorted(item["values"].items())))
            for item in graph["states"]
        ),
        "initial_state_ids": sorted(graph["initial_state_ids"]),
        "edges": sorted(
            (item["from_state_id"], item["action"], item["to_state_id"])
            for item in graph["edges"]
        ),
    }


def run_tlc(work: Path, module: str, expected_distinct: int) -> tuple[dict[str, Any], dict[str, Any]]:
    graph_name = f"{module}.dot"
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
        "-fp",
        str(FP_INDEX),
        "-seed",
        str(SEED),
        "-coverage",
        "1",
        "-dump",
        "dot,actionlabels",
        graph_name,
        "-config",
        CONFIG.name,
        module,
    ]
    run = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    output = run.stdout + "\n" + run.stderr
    forbidden = (
        "Error: The behavior up to this point is:",
        "Invariant TypeOK is violated",
        "Invariant VInv1 is violated",
        "Invariant VInv2 is violated",
        "Invariant VInv3 is violated",
        "Invariant VInv4 is violated",
        "Temporal properties were violated",
    )
    counts = STATES_RE.findall(output)
    depths = DEPTH_RE.findall(output)
    if (
        run.returncode != 0
        or not counts
        or not depths
        or any(marker in output for marker in forbidden)
    ):
        raise ValueError(f"configured TLC run failed: {module}: {output[-3000:]}")
    generated, distinct = map(int, counts[-1])
    depth = int(depths[-1])
    if distinct != expected_distinct:
        raise ValueError(f"configured distinct-state count differs: {module}")
    for name in INVARIANTS:
        if f"<{name} line " not in output:
            raise ValueError(f"configured property lacks positive coverage: {name}")
    graph_path = work / graph_name
    if not graph_path.is_file() or graph_path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError(f"configured DOT graph is absent or too large: {module}")
    projected = project_graph(
        parse_dot_graph(graph_path.read_text(encoding="utf-8")),
        ["maxBal", "votes"],
    )
    if len(projected["states"]) != expected_distinct:
        raise ValueError("projected graph state count differs")
    return (
        {
            "exit_code": 0,
            "states_generated": generated,
            "distinct_states": distinct,
            "search_depth": depth,
            "states_left_on_queue": 0,
            "complete_exhaustive_search": True,
            "configured_specification": "Spec",
            "configured_invariants": INVARIANTS,
            "configured_temporal_properties": PROPERTIES,
            "all_configured_properties_pass": True,
        },
        projected,
    )


def build() -> dict[str, Any]:
    manifest, task, dossier = validate_inputs()
    toolchain = inspect_toolchain()
    expected_distinct = dossier["execution"]["directions"][
        "oracle_behavior_in_candidate"
    ]["distinct_states"]
    with tempfile.TemporaryDirectory(prefix="voteproof-properties-") as raw:
        work = Path(raw)
        copy_modules(work, manifest)
        (work / CONFIG.name).write_bytes(committed(CONFIG))
        (work / "Solution.tla").write_bytes(exact_solution(task))
        with exclusive_host_probe_lock():
            source_result, source_graph = run_tlc(
                work, "VoteProof", expected_distinct
            )
            candidate_result, candidate_graph = run_tlc(
                work, "Solution", expected_distinct
            )
    if source_result != candidate_result:
        raise ValueError("source and exact candidate configured results differ")
    if graph_signature(source_graph) != graph_signature(candidate_graph):
        raise ValueError("source and exact candidate projected graphs differ")
    return {
        "schema_version": "1.0",
        "artifact_kind": "exact_source_candidate_configured_property_audit",
        "task_id": TASK_ID,
        "diagnostic_only": True,
        "official_pass": None,
        "configured_candidate": {
            "source": source_result,
            "candidate": candidate_result,
            "source_candidate_result_match": True,
            "source_candidate_projected_graph_match": True,
            "invariant_gate": "pass",
            "refinement_property_gate": "pass",
            "liveness_gate": "not_applicable_no_upstream_liveness_property",
        },
        "action_reachability": {
            "gate": "pending",
            "reason": (
                "The pinned TLC coverage report does not expose the parameterized "
                "acceptor operator as a named action counter."
            ),
            "invented_action_mapping": False,
        },
        "robustness": {
            "gate": "pending",
            "participant_or_value_permutations_checked": 0,
            "alternate_upstream_finite_scope_available": False,
            "derived_scope_created": False,
        },
        "source_negative_controls": {
            "gate": "pending",
            "source_authored_mutants_or_bad_variants_available": False,
            "invented_mutants_created": False,
        },
        "provenance": {
            "generator": reference(Path(__file__).resolve()),
            "manifest": reference(MANIFEST),
            "source": reference(SOURCE),
            "exact_upstream_config": reference(CONFIG),
            "semantic_contract": reference(CONTRACT),
            "exact_source_identity": reference(IDENTITY),
            "finite_evaluation_dossier": reference(DOSSIER),
            "toolchain": toolchain,
        },
        "claims": {
            "official_pass": None,
            "calibration_acceptance": None,
            "unbounded_correctness": False,
        },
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
            raise SystemExit(f"stale property audit: {OUTPUT.relative_to(ROOT)}")
    else:
        OUTPUT.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
