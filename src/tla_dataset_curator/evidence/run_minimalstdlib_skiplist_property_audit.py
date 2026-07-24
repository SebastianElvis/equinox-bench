#!/usr/bin/env python3
"""Audit the exact skip-list candidate with every pinned upstream config.

The candidate differs from the pinned source only in the outer module name.
Every TLC run uses unchanged upstream config bytes.  This script does not add
or repair a predicate, transition, constant, fairness condition, or scope.
"""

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

import yaml


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.task_eval import (  # noqa: E402
    TLAPLUS_TOOLS_SHA256,
    TLAPLUS_TOOLS_VERSION,
)
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402


TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
UPSTREAM = PACKAGE / "upstream/tlaplus/lockfree_skiplist"
SOURCE = UPSTREAM / "LockfreeSkiplist.tla"
MANIFEST = PACKAGE / "task.yaml"
IDENTITY = PACKAGE / "exact-source-identity.json"
DESTINATION = PACKAGE / "candidate-property-audit.json"
GENERATOR = "src/tla_dataset_curator/evidence/run_minimalstdlib_skiplist_property_audit.py"
HEADER_RE = re.compile(rb"(?m)^-+ MODULE LockfreeSkiplist -+$")
STATS_RE = re.compile(
    r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue\."
)
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)\.")
COVERAGE_RE = re.compile(
    r"<(?P<name>[A-Za-z][A-Za-z0-9_]*) line \d+, col \d+ to line \d+, "
    r"col \d+ of module (?P<module>[A-Za-z][A-Za-z0-9_]*)>\n"
    r"\s+line \d+, col \d+ to line \d+, col \d+ of module "
    r"(?P=module): (?P<count>\d+)"
)
DIRECTIVE_RE = re.compile(r"^(SPECIFICATION|INVARIANT|PROPERTY)\b(.*)$")
CONFIG_NAMES = (
    "LockfreeSkiplist_deadlock.cfg",
    "LockfreeSkiplist_interrupt_reentrancy.cfg",
    "LockfreeSkiplist_liveness.cfg",
    "LockfreeSkiplist_remove_liveness.cfg",
    "LockfreeSkiplist_remove_mark_livelock.cfg",
)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON mapping: {path.relative_to(ROOT)}")
    return value


def parse_config(config: Path) -> dict[str, Any]:
    """Return only directives written in the unchanged upstream config."""
    result: dict[str, Any] = {
        "specification": None,
        "invariants": [],
        "properties": [],
    }
    active: str | None = None
    for raw_line in config.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("\\*"):
            continue
        match = DIRECTIVE_RE.match(line)
        if match:
            directive, remainder = match.groups()
            active = directive
            names = remainder.split()
        elif active in {"INVARIANT", "PROPERTY"} and not re.match(
            r"^(CONSTANTS|CHECK_DEADLOCK)\b", line
        ):
            names = line.split()
        else:
            active = None
            continue
        if active == "SPECIFICATION":
            if len(names) != 1:
                raise ValueError(f"invalid SPECIFICATION directive: {config.name}")
            result["specification"] = names[0]
            active = None
        elif active == "INVARIANT":
            result["invariants"].extend(names)
        elif active == "PROPERTY":
            result["properties"].extend(names)
    if not isinstance(result["specification"], str):
        raise ValueError(f"missing SPECIFICATION directive: {config.name}")
    return result


def exact_candidate() -> bytes:
    source = SOURCE.read_bytes()
    matches = list(HEADER_RE.finditer(source))
    if len(matches) != 1:
        raise ValueError("pinned source must have one LockfreeSkiplist header")
    match = matches[0]
    renamed = re.sub(rb"LockfreeSkiplist", b"Solution", match.group(0), count=1)
    candidate = source[: match.start()] + renamed + source[match.end() :]

    identity = load_json(IDENTITY)
    tasks = identity.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 1:
        raise ValueError("exact-source identity must contain exactly one task")
    task = tasks[0]
    rename = task.get("header_rename", {})
    if task.get("task_id") != TASK_ID:
        raise ValueError("exact-source identity task differs")
    if task.get("classification") != "pass" or task.get("semantic_pass") is not True:
        raise ValueError("exact-source identity has not passed")
    if task.get("source_sha256") != sha256(SOURCE):
        raise ValueError("exact-source identity source digest differs")
    if rename.get("source_sha256") != sha256(SOURCE):
        raise ValueError("header rename source digest differs")
    if rename.get("candidate_sha256") != sha256_bytes(candidate):
        raise ValueError("header-only candidate digest differs")
    if rename.get("reversible_header_only") is not True:
        raise ValueError("header rename is not reversible")
    return candidate


def source_fairness_relation() -> dict[str, Any]:
    text = SOURCE.read_text(encoding="utf-8")
    base = "Spec == Init /\\ [][Next]_vars"
    fair = (
        "SpecFair ==\n"
        "    Spec /\\ (\\A t \\in Threads : WF_vars(ThreadStep(t)))"
    )
    if text.count(base) != 1 or text.count(fair) != 1:
        raise ValueError("source SpecFair is not the pinned fairness extension of Spec")
    return {
        "base_specification": "Spec",
        "fair_specification": "SpecFair",
        "same_init_and_next_by_source_definition": True,
        "only_added_term": "\\A t \\in Threads : WF_vars(ThreadStep(t))",
    }


def pinned_image(image: str) -> dict[str, str]:
    image_id = subprocess.run(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not image_id.startswith("sha256:"):
        raise ValueError("Docker image is not content addressed")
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
        raise ValueError("pinned image contains a different TLA+ Tools JAR")
    return {"docker_image": image, "docker_image_id": image_id, "jar_sha256": jar}


def run_tlc(
    work: Path,
    *,
    module: str,
    config_name: str,
    image_id: str,
    timeout_seconds: int,
) -> dict[str, Any]:
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8",
        "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
        "--entrypoint", "java", image_id, "-Xmx12g", "-cp",
        "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-coverage", "1", "-config", config_name, module,
    ]
    with exclusive_host_probe_lock():
        run = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    output = run.stdout + "\n" + run.stderr
    stats = STATS_RE.search(output)
    depth = DEPTH_RE.search(output)
    if run.returncode != 0 or stats is None or depth is None:
        raise ValueError(
            f"TLC did not exhaust {module} with {config_name}: exit {run.returncode}"
        )
    forbidden = (
        "Error: The behavior up to this point is:",
        "Invariant ",
        "Temporal properties were violated",
        "Deadlock reached",
    )
    if any(marker in output for marker in forbidden):
        raise ValueError(f"TLC reported a property failure: {module}/{config_name}")
    coverage: dict[str, int] = {}
    for match in COVERAGE_RE.finditer(output):
        coverage[match.group("name")] = int(match.group("count"))
    return {
        "states_generated": int(stats.group(1)),
        "distinct_states": int(stats.group(2)),
        "depth": int(depth.group(1)),
        "coverage": coverage,
        "complete_exhaustive_search": True,
        "exit_code": run.returncode,
    }


def run_expected_temporal_counterexample(
    work: Path,
    *,
    module: str,
    config_name: str,
    image_id: str,
    timeout_seconds: int,
) -> dict[str, Any]:
    """Require a TLC lasso for a source-defined unfair specification."""
    command = [
        "docker", "run", "--rm", "--network", "none", "--cpus", "8",
        "--memory", "16g", "-v", f"{work}:/model", "-w", "/model",
        "--entrypoint", "java", image_id, "-Xmx12g", "-cp",
        "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
        "-config", config_name, module,
    ]
    with exclusive_host_probe_lock():
        run = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    output = run.stdout + "\n" + run.stderr
    temporal = "Temporal properties were violated" in output
    lasso = "Back to state" in output or "Stuttering" in output
    if run.returncode == 0 or not temporal or not lasso:
        raise ValueError(
            f"expected temporal lasso was absent: {module}/{config_name}"
        )
    if "Invariant " in output or "Deadlock reached" in output:
        raise ValueError("unfair case failed for a reason other than liveness")
    return {
        "exit_code": run.returncode,
        "temporal_property_violated": True,
        "counterexample_kind": "lasso",
        "expected_verdict_observed": True,
    }


def build(image: str, timeout_seconds: int) -> dict[str, Any]:
    candidate = exact_candidate()
    fairness_relation = source_fairness_relation()
    attestation = pinned_image(image)
    configs = [UPSTREAM / name for name in CONFIG_NAMES]
    if any(not path.is_file() for path in configs):
        raise ValueError("one or more pinned upstream configs are missing")

    identity_task = load_json(IDENTITY)["tasks"][0]
    source_config_digests = {
        item["upstream_path"]: item["sha256"]
        for item in yaml.safe_load(MANIFEST.read_text())["local_files"]
        if item["role"] == "config"
    }
    cases = []
    with tempfile.TemporaryDirectory(prefix="tlabench-skiplist-properties-") as raw:
        base = Path(raw)
        source_work = base / "source"
        candidate_work = base / "candidate"
        shutil.copytree(UPSTREAM, source_work)
        shutil.copytree(UPSTREAM, candidate_work)
        (candidate_work / SOURCE.name).unlink()
        (candidate_work / "Solution.tla").write_bytes(candidate)
        for config in configs:
            upstream_path = f"tlaplus/lockfree_skiplist/{config.name}"
            if source_config_digests.get(upstream_path) != sha256(config):
                raise ValueError(f"manifest digest differs for {config.name}")
            directives = parse_config(config)
            source_result = run_tlc(
                source_work,
                module="LockfreeSkiplist",
                config_name=config.name,
                image_id=attestation["docker_image_id"],
                timeout_seconds=timeout_seconds,
            )
            candidate_result = run_tlc(
                candidate_work,
                module="Solution",
                config_name=config.name,
                image_id=attestation["docker_image_id"],
                timeout_seconds=timeout_seconds,
            )
            for invariant in directives["invariants"]:
                if source_result["coverage"].get(invariant, 0) <= 0:
                    raise ValueError(f"source invariant was not exercised: {invariant}")
                if candidate_result["coverage"].get(invariant, 0) <= 0:
                    raise ValueError(f"candidate invariant was not exercised: {invariant}")
            comparable = ("states_generated", "distinct_states", "depth")
            if any(source_result[key] != candidate_result[key] for key in comparable):
                raise ValueError(f"candidate graph differs for {config.name}")
            if source_result["coverage"] != candidate_result["coverage"]:
                raise ValueError(f"candidate coverage differs for {config.name}")
            cases.append(
                {
                    "case_id": config.stem.removeprefix("LockfreeSkiplist_"),
                    "config": {
                        "path": config.relative_to(ROOT).as_posix(),
                        "sha256": sha256(config),
                        "bytes_unchanged": True,
                    },
                    "configured": directives,
                    "source": source_result,
                    "candidate": candidate_result,
                    "graph_and_coverage_match": True,
                }
            )

        # The source defines SpecFair as Spec plus weak fairness.  Selecting
        # the already-defined Spec is therefore a fairness-only variant for
        # this one config: Init, Next, constants, invariants, property, and
        # finite scope stay byte-for-byte the same.  This is evaluator config
        # selection, not a sixth upstream config.
        fair_config = UPSTREAM / "LockfreeSkiplist_liveness.cfg"
        fair_bytes = fair_config.read_bytes()
        unfair_bytes = fair_bytes.replace(
            b"SPECIFICATION SpecFair", b"SPECIFICATION Spec", 1
        )
        if unfair_bytes == fair_bytes or unfair_bytes.count(b"SPECIFICATION Spec") != 1:
            raise ValueError("could not make the single fairness-only config selection")
        unfair_name = "LockfreeSkiplist_liveness_evaluator_unfair.cfg"
        (source_work / unfair_name).write_bytes(unfair_bytes)
        (candidate_work / unfair_name).write_bytes(unfair_bytes)
        source_unfair = run_expected_temporal_counterexample(
            source_work,
            module="LockfreeSkiplist",
            config_name=unfair_name,
            image_id=attestation["docker_image_id"],
            timeout_seconds=timeout_seconds,
        )
        candidate_unfair = run_expected_temporal_counterexample(
            candidate_work,
            module="Solution",
            config_name=unfair_name,
            image_id=attestation["docker_image_id"],
            timeout_seconds=timeout_seconds,
        )
        if source_unfair != candidate_unfair:
            raise ValueError("candidate unfair lasso verdict differs from source")

    invariant_names = sorted({name for case in cases for name in case["configured"]["invariants"]})
    property_names = sorted({name for case in cases for name in case["configured"]["properties"]})
    fairness_specs = sorted(
        {
            case["configured"]["specification"]
            for case in cases
            if case["configured"]["properties"]
        }
    )
    if len(cases) != 5 or len(invariant_names) != 4 or len(property_names) != 3:
        raise ValueError("unexpected pinned property surface")
    if fairness_specs != ["SpecFair", "SpecRemoveFair"]:
        raise ValueError("unexpected source-defined liveness specifications")

    fairness_cases = [
        {
            "case_id": "active_ops_source_fair",
            "config_case_id": "liveness",
            "specification": "SpecFair",
            "property": "ActiveOpsEventuallyFinish",
            "fairness": "source_defined_weak_fairness_ThreadStep",
            "expected": "pass",
            "source_verdict": "pass",
            "candidate_verdict": "pass",
        },
        {
            "case_id": "remove_bottom_source_fair",
            "config_case_id": "remove_liveness",
            "specification": "SpecRemoveFair",
            "property": "RemoveBottomEventuallyIdle",
            "fairness": "source_defined_weak_fairness_RemoveThreadStep",
            "expected": "pass",
            "source_verdict": "pass",
            "candidate_verdict": "pass",
        },
        {
            "case_id": "remove_mark_source_fair",
            "config_case_id": "remove_mark_livelock",
            "specification": "SpecRemoveFair",
            "property": "RemoveNoMarkLivelock",
            "fairness": "source_defined_weak_fairness_RemoveThreadStep",
            "expected": "pass",
            "source_verdict": "pass",
            "candidate_verdict": "pass",
        },
        {
            "case_id": "active_ops_source_unfair",
            "config_case_id": "liveness",
            "specification": "Spec",
            "property": "ActiveOpsEventuallyFinish",
            "fairness": "none_source_defined_Spec",
            "expected": "temporal_counterexample",
            "source_verdict": "temporal_counterexample",
            "candidate_verdict": "temporal_counterexample",
            "source_evidence": source_unfair,
            "candidate_evidence": candidate_unfair,
            "evaluator_config_selection": {
                "upstream_config": fair_config.relative_to(ROOT).as_posix(),
                "upstream_config_sha256": sha256_bytes(fair_bytes),
                "derived_config_sha256": sha256_bytes(unfair_bytes),
                "only_change": "SPECIFICATION_SpecFair_to_existing_source_Spec",
                "constants_changed": False,
                "invariants_changed": False,
                "property_changed": False,
                "init_or_next_definition_changed": False,
                "finite_scope_changed": False,
                "is_upstream_config": False,
            },
        },
    ]

    return {
        "schema_version": "1.0",
        "artifact_kind": "exact_identity_candidate_upstream_config_property_audit",
        "task_id": TASK_ID,
        "generation": {
            "generator": GENERATOR,
            "candidate_change": "module_header_LockfreeSkiplist_to_Solution_only",
            "protocol_semantics_added": False,
            "predicates_added": False,
            "constants_or_scope_added": False,
            "upstream_config_bytes_modified": False,
            "evaluator_fairness_only_config_selection": True,
        },
        "inputs": {
            "source": {"path": SOURCE.relative_to(ROOT).as_posix(), "sha256": sha256(SOURCE)},
            "manifest": {"path": MANIFEST.relative_to(ROOT).as_posix(), "sha256": sha256(MANIFEST)},
            "exact_source_identity": {
                "path": IDENTITY.relative_to(ROOT).as_posix(), "sha256": sha256(IDENTITY)
            },
            "candidate_sha256": sha256_bytes(candidate),
            "identity_candidate_sha256": identity_task["header_rename"]["candidate_sha256"],
            "source_fairness_relation": fairness_relation,
        },
        "execution": {
            **attestation,
            "network": "none",
            "workers": 1,
            "cpu_limit": 8,
            "memory_limit_gib": 16,
            "max_heap_gib": 12,
            "timeout_seconds_per_run": timeout_seconds,
            "toolchain": {
                "pinned": True,
                "version": TLAPLUS_TOOLS_VERSION,
                "sha256": TLAPLUS_TOOLS_SHA256,
            },
        },
        "cases": cases,
        "fairness_cases": fairness_cases,
        "summary": {
            "config_count": len(cases),
            "configured_invariants": invariant_names,
            "configured_temporal_properties": property_names,
            "source_defined_fair_specifications": fairness_specs,
            "all_source_and_candidate_runs_exhausted": True,
            "all_graphs_and_coverage_match": True,
            "candidate_safety_gate": "pass",
            "candidate_positive_liveness_under_source_fairness": "pass",
            "fairness_case_count": len(fairness_cases),
            "fairness_discrimination": "pass_source_defined_Spec_unfair_lasso",
            "candidate_liveness_fairness_gate": "pass",
        },
        "claims": {"official_pass": None, "calibration_acceptance": None},
    }


def render(image: str, timeout_seconds: int) -> bytes:
    return (json.dumps(build(image, timeout_seconds), indent=2, sort_keys=True) + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="tla-agent-bench:semantic-current")
    parser.add_argument("--timeout-seconds", type=int, default=600)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = render(args.image, args.timeout_seconds)
    if args.check:
        if not DESTINATION.is_file() or DESTINATION.read_bytes() != content:
            raise SystemExit(f"stale property audit: {DESTINATION.relative_to(ROOT)}")
        return 0
    DESTINATION.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
