#!/usr/bin/env python3
"""Extract exact labelled traces for the pinned cigarette-smokers model."""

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


TASK_ID = "cigarette-smokers-synchronization"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/specifications/CigaretteSmokers/APCigaretteSmokers.tla"
PROTOCOL = PACKAGE / "upstream/specifications/CigaretteSmokers/CigaretteSmokers.tla"
UPSTREAM_CONFIG = PACKAGE / "upstream/specifications/CigaretteSmokers/APCigaretteSmokers.cfg"
CONFIG = PACKAGE / "semantic-small.cfg"
CONTRACT = PACKAGE / "semantic-contract.yaml"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
MANIFEST = PACKAGE / "breadth-task.yaml"
IDENTITY = ROOT / "registry/declared-surface-cigarette-smokers-exact-config-v1.json"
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


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path}: expected YAML mapping")
    return value


def evidence(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)}


def load_script(path: str, name: str):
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


def validate_inputs() -> dict[str, Any]:
    manifest = load_yaml(MANIFEST)
    require(manifest.get("task_id") == TASK_ID, "manifest task differs")
    require(manifest.get("source", {}).get("commit")
            == "47b0e2cc0268836b89f5ce451f38e5df5f1cf773", "source commit differs")
    local = {
        PACKAGE / item["local_path"]: item.get("sha256")
        for item in manifest.get("local_files", [])
        if isinstance(item, dict) and isinstance(item.get("local_path"), str)
    }
    for path in (SOURCE, PROTOCOL, UPSTREAM_CONFIG):
        require(local.get(path) == sha256(path), f"manifest source hash differs: {path}")
    contract = load_yaml(CONTRACT)
    require(contract.get("oracle_module") == "APCigaretteSmokers"
            and contract.get("variables") == ["smokers", "dealer"]
            and contract.get("init_operator") == "Init"
            and contract.get("next_operator") == "Next", "semantic contract differs")
    require(CONFIG.read_text(encoding="utf-8")
            == "CONSTANTS\n  Ingredients <- IngredientsVal\n  Offers <- OffersVal\n",
            "exact finite configuration differs")
    dossier = load_yaml(DOSSIER)
    require(dossier.get("task_id") == TASK_ID, "finite dossier task differs")
    require(dossier.get("finite_scope", {}).get("config_text_sha256") == sha256(CONFIG),
            "finite dossier config hash differs")
    report = load_json(IDENTITY)
    tasks = report.get("tasks")
    require(isinstance(tasks, list) and len(tasks) == 1, "identity task count differs")
    task = tasks[0]
    require(task.get("task_id") == TASK_ID and task.get("classification") == "pass"
            and task.get("semantic_pass") is True, "exact identity did not pass")
    require(task.get("source_sha256") == sha256(SOURCE)
            and task.get("config_sha256") == sha256(UPSTREAM_CONFIG),
            "identity source or config hash differs")
    for direction in ("oracle_behavior_in_candidate", "candidate_behavior_in_oracle"):
        result = task.get("directions", {}).get(direction, {})
        require((result.get("states_generated"), result.get("distinct_states"),
                 result.get("depth"), result.get("verdict")) == (21, 6, 2, "pass"),
                f"identity direction differs: {direction}")
    source = PROTOCOL.read_text(encoding="utf-8")
    next_match = re.search(r"(?m)^Next\s*==\s*(.*)$", source)
    require(next_match is not None and next_match.group(1).strip()
            == r"startSmoking \/ stopSmoking", "protocol Next alias differs")
    definitions = re.findall(r"(?m)^(startSmoking|stopSmoking)\s*==", source)
    require(definitions == ["startSmoking", "stopSmoking"], "protocol action definitions differ")
    root = SOURCE.read_text(encoding="utf-8")
    require(len(re.findall(r"(?m)^INSTANCE CigaretteSmokers\s*$", root)) == 1,
            "checker root no longer has the exact protocol INSTANCE")
    return task


def extract() -> tuple[dict[str, Any], dict[str, Any]]:
    identity = validate_inputs()
    wrapper = "\n".join([
        "---------------- MODULE CigaretteSmokersTraceBasis ----------------",
        "EXTENDS APCigaretteSmokers",
        "TraceInit == Init",
        r"TraceNext == startSmoking \/ stopSmoking",
        "ProjectedState == <<smokers, dealer>>",
        "===================================================================",
        "",
    ])
    with tempfile.TemporaryDirectory(prefix="cigarette-smokers-traces-") as raw:
        work = Path(raw)
        (work / "CigaretteSmokersTraceBasis.tla").write_text(wrapper, encoding="utf-8")
        (work / "CigaretteSmokersTraceBasis.cfg").write_text(
            CONFIG.read_text(encoding="utf-8")
            + "INIT TraceInit\nNEXT TraceNext\nCHECK_DEADLOCK FALSE\n", encoding="utf-8",
        )
        graph_path = work / "graph.dot"
        command = [
            "docker", "run", "--rm", "--network", "none", "--cpus", "8", "--memory", "16g",
            "-v", f"{work}:/work", "-v", f"{SOURCE.parent}:/source:ro", "-w", "/work",
            "--entrypoint", "java", IMAGE_ID, "-DTLA-Library=/source",
            "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup", "-workers", "1",
            "-fp", str(FP_INDEX), "-seed", str(SEED), "-deadlock",
            "-config", "CigaretteSmokersTraceBasis.cfg", "-dump", "dot,actionlabels,snapshot",
            graph_path.name, "CigaretteSmokersTraceBasis",
        ]
        with exclusive_host_probe_lock():
            toolchain = inspect_toolchain()
            run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        output = run.stdout + "\n" + run.stderr
        require(run.returncode == 0, "TLC graph extraction failed: " + output[-2000:])
        counts = STATES_RE.search(output)
        depth = DEPTH_RE.search(output)
        require(counts is not None and depth is not None, "TLC did not report exact exhaustion")
        generated, distinct = map(int, counts.groups())
        require((generated, distinct, int(depth.group(1))) == (15, 6, 2),
                "exact direct graph counts differ")
        require(graph_path.is_file() and graph_path.stat().st_size < 1024 * 1024,
                "exact DOT graph is absent or too large")
        raw_graph = parse_dot_graph(graph_path.read_text(encoding="utf-8"))
        require(len(raw_graph.states) == 6, "DOT graph state count differs")
        projected = project_graph(raw_graph, ["smokers", "dealer"])
        traces = enumerate_positive_traces(raw_graph, projected, count=20, max_depth=4)
    payload = {
        "schema_version": "1.0", "artifact_kind": "bounded_projected_trace_basis",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "projection": {"variables": ["smokers", "dealer"],
                       "auxiliary_state_semantics": "exact full-state projection"},
        "determinism": {"seed": SEED, "fingerprint_polynomial_index": FP_INDEX,
                        "workers": 1, "trace_order": "breadth_first_sorted_action_target"},
        "limits": {"timeout_seconds": 120, "max_raw_states": 100,
                   "max_graph_bytes": 1024 * 1024, "requested_positive_traces": 20,
                   "max_trace_depth": 4, "fail_closed_on_timeout_or_truncation": True},
        "exhaustion": {"states_generated": generated, "distinct_raw_states": distinct,
                       "search_depth": int(depth.group(1)), "states_left_on_queue": 0},
        "projected_graph": projected, "positive_traces": traces,
        "trace_shortfall": 20 - len(traces),
        "provenance": {"generator": evidence(Path(__file__).resolve()),
                       "manifest": evidence(MANIFEST), "semantic_contract": evidence(CONTRACT),
                       "semantic_small_config": evidence(CONFIG),
                       "finite_evaluation_dossier": evidence(DOSSIER),
                       "exact_source_identity": evidence(IDENTITY),
                       "source_modules": [evidence(SOURCE), evidence(PROTOCOL)],
                       "exact_upstream_config": evidence(UPSTREAM_CONFIG), "toolchain": toolchain,
                       "action_label_adapter": {
                           "method": "expand_exact_inherited_Next_alias",
                           "expression": r"startSmoking \/ stopSmoking",
                           "changes_transition_relation": False,
                       }},
        "claims": {"machine_extracted_from_exhausted_oracle_graph": True,
                   "unbounded_completeness": False, "official_benchmark_pass": None},
    }
    payload = load_script(
        "scripts/select_action_covering_projected_traces.py", "cigarette_trace_selector"
    ).select(payload)
    require(payload["projected_graph"]["actions"] == ["startSmoking", "stopSmoking"],
            "exact labelled action inventory differs")
    edge_counts = Counter(item["action"] for item in payload["projected_graph"]["edges"])
    require(edge_counts == {"startSmoking": 3, "stopSmoking": 9},
            "exact labelled edge counts differ")
    source_text = PROTOCOL.read_text(encoding="utf-8")
    source_actions = []
    for name in ("startSmoking", "stopSmoking"):
        match = re.search(rf"(?m)^{name}\s*==", source_text)
        assert match is not None
        trace_ids = [trace["trace_id"] for trace in payload["positive_traces"]
                     if any(step["action"] == name for step in trace["steps"])]
        require(trace_ids, f"exact action is not trace-covered: {name}")
        source_actions.append({"name": name, "parameters": [],
                               "line": source_text[:match.start()].count("\n") + 1,
                               "projected_edge_count": edge_counts[name],
                               "reachable_in_exact_graph": True, "positive_trace_ids": trace_ids})
    action = {
        "schema_version": "1.0", "artifact_kind": "exact_source_action_reachability",
        "task_id": TASK_ID, "diagnostic_only": True, "official_pass": None,
        "coverage": {"source_disjunct_count": 2, "reachable_disjunct_count": 2,
                     "unreachable_disjunct_count": 0,
                     "reachable_actions": ["startSmoking", "stopSmoking"],
                     "unreachable_actions": [], "every_required_action_reachable": True,
                     "every_reachable_action_has_positive_trace": True},
        "source_actions": source_actions,
        "identity_reconciliation": {"direct_next_states_generated": 15,
                                    "identity_states_generated_per_direction": 21,
                                    "generated_state_delta": 6,
                                    "distinct_state_graph_identical": True,
                                    "exact_scope_identical": True,
                                    "identity_distinct_states": identity["directions"]
                                    ["oracle_behavior_in_candidate"]["distinct_states"],
                                    "identity_search_depth": identity["directions"]
                                    ["oracle_behavior_in_candidate"]["depth"],
                                    "reason": "identity comparison adds one stuttering attempt per exact state"},
        "provenance": {"generator": evidence(Path(__file__).resolve()),
                       "protocol_source": evidence(PROTOCOL), "checker_source": evidence(SOURCE),
                       "exact_source_identity": evidence(IDENTITY), "projected_trace_basis": None,
                       "toolchain": toolchain},
    }
    return payload, action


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
            prefix="cigarette-positive-", suffix=".json", dir=PACKAGE, delete=False
        ) as temporary:
            temporary.write(positive_bytes)
            temporary_path = Path(temporary.name)
        negative_payload = load_script(
            "scripts/derive_negative_projected_traces.py", "cigarette_negative"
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
            raise SystemExit("stale cigarette-smokers trace evidence: " + ", ".join(stale))
    else:
        for path, content in outputs:
            path.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
