#!/usr/bin/env python3
"""Extract exact finite trace evidence for ArmoniK TaskProcessing1."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.breadth_eval import TLAPLUS_TOOLS_SHA256, TLAPLUS_TOOLS_VERSION  # noqa: E402
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.projected_trace_basis import (  # noqa: E402
    enumerate_positive_traces,
    parse_dot_graph,
    project_graph,
)


TASK_ID = "armonik-task-processing-1"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/specs/TaskProcessing1.tla"
CONFIG = PACKAGE / "upstream/specs/TaskProcessing1.cfg"
TASK_STATES = PACKAGE / "upstream/specs/TaskStates.tla"
DENUMERABLE = PACKAGE / "upstream/specs/DenumerableSets.tla"
FUNCTIONS = PACKAGE / "upstream/external/community-modules/modules/Functions.tla"
FOLDS = PACKAGE / "upstream/external/community-modules/modules/Folds.tla"
MANIFEST = PACKAGE / "breadth-task.yaml"
IDENTITY = ROOT / "registry/declared-surface-armonik-task-processing-1-exact-config-v1.json"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
ACTION_AUDIT = PACKAGE / "action-reachability.json"
IMAGE_ID = "sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27"
SEED = 20260721
FP_INDEX = 0
STATES_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue")
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path}: expected JSON mapping")
    return value


def evidence(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def module(path: str, name: str):
    location = ROOT / path
    spec = importlib.util.spec_from_file_location(name, location)
    assert spec is not None and spec.loader is not None
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def inspect_toolchain() -> dict[str, str]:
    image = subprocess.run(
        ["docker", "image", "inspect", IMAGE_ID, "--format", "{{.Id}}"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()
    require(image == IMAGE_ID, "Docker image ID differs")
    jar = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum",
         IMAGE_ID, "/opt/tla/tla2tools.jar"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.split()[0]
    require(jar == TLAPLUS_TOOLS_SHA256, "TLA+ Tools JAR differs")
    return {"docker_image": IMAGE_ID, "docker_image_id": image,
            "tla_tools_version": TLAPLUS_TOOLS_VERSION, "tla_tools_sha256": jar}


def identity_task() -> dict[str, Any]:
    report = load_json(IDENTITY)
    tasks = report.get("tasks")
    require(isinstance(tasks, list) and len(tasks) == 1, "identity report task count differs")
    task = tasks[0]
    require(task.get("task_id") == TASK_ID, "identity report task differs")
    require(task.get("classification") == "pass" and task.get("semantic_pass") is True,
            "exact source identity did not pass")
    require(task.get("source_sha256") == sha256(SOURCE), "identity source hash differs")
    require(task.get("config_sha256") == sha256(CONFIG), "identity config hash differs")
    for direction in ("oracle_behavior_in_candidate", "candidate_behavior_in_oracle"):
        result = task.get("directions", {}).get(direction, {})
        require((result.get("distinct_states"), result.get("depth"), result.get("verdict"))
                == (216, 6, "pass"), f"identity direction differs: {direction}")
    require(report.get("execution", {}).get("docker_image") == IMAGE_ID,
            "identity report Docker image differs")
    return task


def validate_manifest() -> None:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    require(isinstance(manifest, dict) and manifest.get("task_id") == TASK_ID,
            "source manifest task differs")
    require(manifest.get("source", {}).get("commit")
            == "167ed97711558100a6ba23ef94a7d213f2c2ad14",
            "primary source commit differs")
    local = {
        PACKAGE / item["local_path"]: item.get("sha256")
        for item in manifest.get("local_files", [])
        if isinstance(item, dict) and isinstance(item.get("local_path"), str)
    }
    for path in (SOURCE, CONFIG, TASK_STATES, DENUMERABLE, FUNCTIONS, FOLDS):
        require(local.get(path) == sha256(path),
                f"manifest does not pin current source input: {path.relative_to(ROOT)}")


def exact_config_prefix() -> str:
    text = CONFIG.read_text(encoding="utf-8")
    match = re.fullmatch(
        r"(?s)(CONSTANTS\s+Task = \{t, u, v\}\s+IsDenumerableSet <- IsFiniteSet)\s+"
        r"SPECIFICATION\s+Spec\s+INVARIANTS\s+TypeOk\s+PROPERTY\s+"
        r"PermanentFinalization\s+EventualDeallocation\s+EventualProcessing\s+"
        r"EventualFinalization\s+EventualQuiescence\s*",
        text,
    )
    require(match is not None, "pinned upstream configuration text differs")
    return match.group(1) + "\n"


def source_actions() -> list[dict[str, Any]]:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r"(?ms)^Next\s*==\s*(.*?)^\(\*\*\n \* FAIRNESS", text)
    require(match is not None, "source Next body is not unique")
    expected = ["RegisterTasks", "StageTasks", "DiscardTasks", "AssignTasks",
                "ReleaseTasks", "ProcessTasks", "FinalizeTasks", "Terminating"]
    definitions = {
        name: ([part.strip() for part in raw.split(",") if part.strip()],
               text[:offset].count("\n") + 1)
        for name, raw, offset in (
            (item.group(1), item.group(2), item.start())
            for item in re.finditer(
                r"(?m)^([A-Za-z][A-Za-z0-9_]*)\(([^)]*)\)\s*==", text
            )
        )
    }
    nullary = {
        item.group(1): text[:item.start()].count("\n") + 1
        for item in re.finditer(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\s*==", text)
    }
    records = []
    for name in expected[:-1]:
        require(definitions.get(name, (None,))[0] == ["T"], f"source signature differs: {name}")
        records.append({"name": name, "parameters": ["T"], "line": definitions[name][1]})
    require("Terminating" in nullary, "source Terminating definition is absent")
    records.append({"name": "Terminating", "parameters": [], "line": nullary["Terminating"]})
    body_names = re.findall(
        r"(?m)^\s*\\/\s+([A-Za-z][A-Za-z0-9_]*)\s*(?:\(|$)", match.group(1)
    )
    require(body_names == expected, "source Next action inventory or order differs")
    return records


def extract() -> tuple[dict[str, Any], dict[str, Any]]:
    validate_manifest()
    identity = identity_task()
    actions = source_actions()
    wrapper = "\n".join([
        "---------------- MODULE ArmonikProjectedTraceBasis ----------------",
        "EXTENDS TaskProcessing1",
        "TraceInit == Init",
        "TraceNext == Next",
        "ProjectedState == <<taskState>>",
        "==================================================================",
        "",
    ])
    with tempfile.TemporaryDirectory(prefix="armonik-task-processing-traces-") as raw:
        work = Path(raw)
        (work / "ArmonikProjectedTraceBasis.tla").write_text(wrapper, encoding="utf-8")
        (work / "ArmonikProjectedTraceBasis.cfg").write_text(
            exact_config_prefix() + "INIT TraceInit\nNEXT TraceNext\nCHECK_DEADLOCK FALSE\n",
            encoding="utf-8",
        )
        graph_path = work / "graph.dot"
        library = ":".join(["/specs", "/community"])
        command = [
            "docker", "run", "--rm", "--network", "none", "--cpus", "8", "--memory", "16g",
            "-v", f"{work}:/work", "-v", f"{SOURCE.parent}:/specs:ro",
            "-v", f"{PACKAGE / 'upstream/external/community-modules/modules'}:/community:ro",
            "-w", "/work", "--entrypoint", "java", IMAGE_ID, f"-DTLA-Library={library}",
            "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
            "-fp", str(FP_INDEX), "-seed", str(SEED), "-deadlock",
            "-config", "ArmonikProjectedTraceBasis.cfg", "-dump", "dot,actionlabels,snapshot",
            graph_path.name, "ArmonikProjectedTraceBasis",
        ]
        with exclusive_host_probe_lock():
            toolchain = inspect_toolchain()
            run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        output = run.stdout + "\n" + run.stderr
        require(run.returncode == 0, "TLC graph extraction failed: " + output[-2000:])
        counts = STATES_RE.search(output)
        depth = DEPTH_RE.search(output)
        require(counts is not None and depth is not None, "TLC did not report complete exhaustion")
        generated, distinct = map(int, counts.groups())
        require((generated, distinct, int(depth.group(1))) == (1123, 216, 6),
                "exact direct graph counts differ")
        require(graph_path.is_file() and graph_path.stat().st_size < 16 * 1024 * 1024,
                "exact DOT graph is absent or too large")
        raw_graph = parse_dot_graph(graph_path.read_text(encoding="utf-8"))
        require(len(raw_graph.states) == distinct, "DOT state count differs")
        projected = project_graph(raw_graph, ["taskState"])
        traces = enumerate_positive_traces(raw_graph, projected, count=20, max_depth=8)
    payload = {
        "schema_version": "1.0", "artifact_kind": "bounded_projected_trace_basis",
        "diagnostic_only": True, "official_pass": None, "task_id": TASK_ID,
        "projection": {"variables": ["taskState"],
                       "auxiliary_state_semantics": "exact full-state projection"},
        "determinism": {"seed": SEED, "fingerprint_polynomial_index": FP_INDEX, "workers": 1,
                        "trace_order": "breadth_first_sorted_action_target"},
        "limits": {"timeout_seconds": 120, "max_raw_states": 1000,
                   "max_graph_bytes": 16 * 1024 * 1024,
                   "requested_positive_traces": 20, "max_trace_depth": 8,
                   "fail_closed_on_timeout_or_truncation": True},
        "exhaustion": {"states_generated": generated, "distinct_raw_states": distinct,
                       "states_left_on_queue": 0, "search_depth": int(depth.group(1))},
        "projected_graph": projected,
        "positive_traces": traces, "trace_shortfall": 20 - len(traces),
        "provenance": {"generator": evidence(Path(__file__).resolve()),
                       "manifest": evidence(MANIFEST), "exact_source_identity": evidence(IDENTITY),
                       "exact_upstream_config": evidence(CONFIG),
                       "source_modules": [evidence(path) for path in
                                          (SOURCE, TASK_STATES, DENUMERABLE, FUNCTIONS, FOLDS)],
                       "toolchain": toolchain},
        "claims": {"machine_extracted_from_exhausted_oracle_graph": True,
                   "unbounded_completeness": False, "official_benchmark_pass": None},
    }
    payload = module("scripts/select_action_covering_projected_traces.py", "armonik_selector").select(payload)
    edge_counts = Counter(item["action"] for item in payload["projected_graph"]["edges"])
    names = [item["name"] for item in actions]
    require(set(payload["projected_graph"]["actions"]) == set(names),
            "DOT action inventory differs from exact source Next")
    source_records = []
    for item in actions:
        traces_for_action = [trace["trace_id"] for trace in payload["positive_traces"]
                             if any(step["action"] == item["name"] for step in trace["steps"])]
        require(edge_counts[item["name"]] > 0 and traces_for_action,
                f"source action is not covered: {item['name']}")
        source_records.append({**item, "projected_edge_count": edge_counts[item["name"]],
                               "reachable_in_exact_graph": True,
                               "positive_trace_ids": traces_for_action})
    action_audit = {
        "schema_version": "1.0", "artifact_kind": "exact_source_action_reachability",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "coverage": {"source_disjunct_count": len(actions),
                     "reachable_disjunct_count": len(actions), "unreachable_disjunct_count": 0,
                     "reachable_actions": sorted(edge_counts), "unreachable_actions": [],
                     "every_required_action_reachable": True,
                     "every_reachable_action_has_positive_trace": True},
        "source_actions": source_records,
        "identity_reconciliation": {"direct_next_states_generated": generated,
                                    "identity_states_generated_per_direction": 1339,
                                    "generated_state_delta": 216,
                                    "distinct_state_graph_identical": True,
                                    "exact_scope_identical": True,
                                    "identity_distinct_states": identity["directions"]
                                    ["oracle_behavior_in_candidate"]["distinct_states"],
                                    "identity_search_depth": identity["directions"]
                                    ["oracle_behavior_in_candidate"]["depth"],
                                    "reason": "identity comparison adds one stuttering attempt per exact state"},
        "provenance": {"generator": evidence(Path(__file__).resolve()), "source": evidence(SOURCE),
                       "exact_upstream_config": evidence(CONFIG),
                       "exact_source_identity": evidence(IDENTITY), "projected_trace_basis": None,
                       "toolchain": toolchain},
    }
    return payload, action_audit


def rendered() -> tuple[bytes, bytes, bytes]:
    positive, action = extract()
    positive_bytes = (json.dumps(positive, indent=2, sort_keys=True) + "\n").encode()
    action["provenance"]["projected_trace_basis"] = {
        "path": POSITIVE.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(positive_bytes).hexdigest(),
    }
    action_bytes = (json.dumps(action, indent=2, sort_keys=True) + "\n").encode()
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="armonik-positive-", suffix=".json", dir=PACKAGE, delete=False
        ) as temporary:
            temporary.write(positive_bytes)
            temporary_path = Path(temporary.name)
        negative_payload = module(
            "scripts/derive_negative_projected_traces.py", "armonik_negative"
        ).derive(temporary_path)
        negative_payload["provenance"]["positive_trace_basis"]["path"] = (
            POSITIVE.relative_to(ROOT).as_posix()
        )
        negative_bytes = (
            json.dumps(negative_payload, indent=2, sort_keys=True) + "\n"
        ).encode()
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return positive_bytes, negative_bytes, action_bytes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    positive, negative, action = rendered()
    outputs = ((POSITIVE, positive), (NEGATIVE, negative), (ACTION_AUDIT, action))
    if args.check:
        stale = [path.relative_to(ROOT).as_posix() for path, content in outputs
                 if not path.is_file() or path.read_bytes() != content]
        if stale:
            raise SystemExit("stale ArmoniK trace evidence: " + ", ".join(stale))
    else:
        for path, content in outputs:
            path.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
