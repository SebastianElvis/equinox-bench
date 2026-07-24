#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from tla_agent_bench.task_eval import (  # noqa: E402
    TLAPLUS_TOOLS_SHA256,
    TLAPLUS_TOOLS_VERSION,
)
from tla_agent_bench.host_lock import exclusive_host_probe_lock  # noqa: E402
from tla_agent_bench.projected_trace_basis import (  # noqa: E402
    enumerate_positive_traces,
    parse_dot_graph,
    project_graph,
)


IMAGE = "tla-agent-bench:semantic-current"
SEED = 20260721
FP_INDEX = 0
MAX_GRAPH_BYTES = 16 * 1024 * 1024
MODULE_ROLES = {"root", "dependency", "external_dependency"}
DEPTH_RE = re.compile(r"depth of the complete state graph search is (\d+)")
STATES_RE = re.compile(r"(\d+) states generated, (\d+) distinct states found, 0 states left on queue")


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def remove_container(cidfile: Path) -> None:
    if not cidfile.is_file():
        return
    container_id = cidfile.read_text(encoding="utf-8").strip()
    if container_id:
        subprocess.run(
            ["docker", "rm", "-f", container_id],
            cwd=ROOT,
            check=False,
            capture_output=True,
        )


def committed(path: Path) -> bytes:
    relative = path.relative_to(ROOT).as_posix()
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    if path.is_symlink() or not path.is_file() or path.read_bytes() != result.stdout:
        raise ValueError(f"committed input has worktree drift: {relative}")
    return result.stdout


def load_yaml(path: Path) -> tuple[dict[str, Any], bytes]:
    content = committed(path)
    value = yaml.safe_load(content)
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML mapping: {path}")
    return value, content


def safe_local(package: Path, value: Any) -> Path:
    if not isinstance(value, str) or not value:
        raise ValueError("manifest local_path must be nonempty")
    relative = PurePosixPath(value)
    if relative.is_absolute() or ".." in relative.parts or relative.as_posix() != value:
        raise ValueError("manifest local_path is unsafe")
    path = package.joinpath(*relative.parts)
    resolved = path.resolve()
    resolved.relative_to(package.resolve())
    return path


def inspect_toolchain(image: str) -> dict[str, Any]:
    inspect = subprocess.run(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    image_id = inspect.stdout.strip()
    jar = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--entrypoint",
            "sha256sum",
            image,
            "/opt/tla/tla2tools.jar",
        ],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    jar_hash = jar.stdout.split()[0]
    if jar_hash != TLAPLUS_TOOLS_SHA256:
        raise ValueError("container does not contain the pinned TLA+ Tools JAR")
    return {
        "docker_image": image,
        "docker_image_id": image_id,
        "tla_tools_version": TLAPLUS_TOOLS_VERSION,
        "tla_tools_sha256": jar_hash,
    }


def wrapper_text(
    contract: dict[str, Any],
    *,
    predefined_scope_operators: set[str] | None = None,
) -> str:
    unsupported = {
        key
        for key in (
            "nullary_operator_overrides",
            "config_model_value_substitutions",
        )
        if contract.get(key)
    }
    if unsupported:
        raise ValueError(
            "trace wrapper does not safely support: "
            + ", ".join(sorted(unsupported))
        )
    upstream = contract.get("upstream_module")
    variables = contract.get("variables")
    if not isinstance(upstream, str) or not isinstance(variables, list) or not variables:
        raise ValueError("semantic contract lacks upstream module or variables")
    extra_constants = contract.get("config_scope_constants", [])
    if not isinstance(extra_constants, list):
        raise ValueError("config_scope_constants must be a list")
    declarations = f"CONSTANTS {', '.join(extra_constants)}\n" if extra_constants else ""
    scope_operators = contract.get("config_scope_operators", {})
    parameters = contract.get("config_scope_operator_parameters", {})
    predefined = predefined_scope_operators or set()
    rendered_operators = []
    for name, expression in scope_operators.items():
        if name in predefined:
            continue
        args = parameters.get(name, [])
        signature = f"{name}({', '.join(args)})" if args else name
        rendered_operators.append(f"{signature} == {expression}")
    init_path = contract.get("upstream_init_operator_path") or [contract.get("init_operator", "Init")]
    next_path = contract.get("upstream_next_operator_path") or [contract.get("next_operator", "Next")]
    return "\n".join(
        [
            "---------------- MODULE ProjectedTraceBasis ----------------",
            f"EXTENDS {upstream}, TLC, Naturals",
            declarations.rstrip(),
            *rendered_operators,
            f"TraceInit == {'!'.join(init_path)}",
            f"TraceNext == {'!'.join(next_path)}",
            f"ProjectedState == <<{', '.join(variables)}>>",
            "=============================================================",
            "",
        ]
    )


def extract(
    task_id: str,
    *,
    output: Path,
    trace_count: int,
    max_depth: int,
    max_states: int,
    timeout_seconds: int,
    image: str = IMAGE,
) -> dict[str, Any]:
    package = ROOT / "dataset" / "tasks" / task_id
    manifest, manifest_content = load_yaml(package / "task.yaml")
    contract, contract_content = load_yaml(package / "analysis/semantic-validation/contract.yaml")
    dossier, dossier_content = load_yaml(package / "finite-evaluation-dossier.yaml")
    config_content = committed(package / "analysis/semantic-validation/config.cfg")
    if manifest.get("task_id") != task_id or dossier.get("task_id") != task_id:
        raise ValueError("task identity differs across committed inputs")
    if (
        dossier.get("generation", {}).get("mode")
        != "mechanical_exact_source_promotion_v1"
    ):
        raise ValueError("task lacks a mechanical finite-execution record")
    expected_distinct = dossier["execution"]["directions"][
        "upstream_behavior_in_wrapper"
    ]["distinct_states"]
    if expected_distinct > max_states:
        raise ValueError("promoted finite graph exceeds max_states before execution")

    module_dirs: list[str] = []
    module_names: dict[str, str] = {}
    source_hashes = []
    upstream_definitions: set[str] = set()
    for item in manifest.get("local_files", []):
        if item.get("role") not in MODULE_ROLES or not item.get(
            "local_path", ""
        ).endswith(".tla"):
            continue
        path = safe_local(package, item["local_path"])
        content = committed(path)
        digest = sha256(content)
        if digest != item.get("sha256"):
            raise ValueError(f"manifest module hash drift: {item['local_path']}")
        name = path.name
        previous = module_names.get(name)
        if previous is not None and previous != digest:
            raise ValueError(f"ambiguous module filename: {name}")
        module_names[name] = digest
        if name == f"{contract['upstream_module']}.tla":
            upstream_definitions = set(
                re.findall(
                    r"(?m)^[ \t]*([A-Za-z][A-Za-z0-9_]*)"
                    r"(?:\([^\n=]*\))?[ \t]*==",
                    content.decode("utf-8"),
                )
            )
        directory = f"/task/{path.parent.relative_to(package).as_posix()}"
        if directory not in module_dirs:
            module_dirs.append(directory)
        source_hashes.append(
            {
                "role": item["role"],
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": digest,
            }
        )
    if f"{contract['upstream_module']}.tla" not in module_names:
        raise ValueError("upstream module is not a unique committed manifest module")
    toolchain: dict[str, Any]
    with tempfile.TemporaryDirectory(prefix=f"trace-basis-{task_id}-") as raw:
        work = Path(raw)
        (work / "ProjectedTraceBasis.tla").write_text(
            wrapper_text(
                contract,
                predefined_scope_operators=upstream_definitions,
            ),
            encoding="utf-8",
        )
        (work / "ProjectedTraceBasis.cfg").write_bytes(
            config_content
            + (b"\n" if config_content and not config_content.endswith(b"\n") else b"")
            + b"INIT TraceInit\nNEXT TraceNext\nCHECK_DEADLOCK FALSE\n"
        )
        library = ":".join(module_dirs)
        cidfile = work / "container.cid"
        command = [
            "docker",
            "run",
            "--rm",
            "--cidfile",
            str(cidfile),
            "--network",
            "none",
            "--cpus",
            "8",
            "--memory",
            "16g",
            "--entrypoint",
            "java",
            "-v",
            f"{work}:/work",
            "-v",
            f"{package}:/task:ro",
            "-w",
            "/work",
            image,
            f"-DTLA-Library={library}",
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
            "-deadlock",
            "-config",
            "ProjectedTraceBasis.cfg",
            "-dump",
            "dot,actionlabels,snapshot",
            "graph.dot",
            "ProjectedTraceBasis",
        ]
        with exclusive_host_probe_lock():
            toolchain = inspect_toolchain(image)
            try:
                process = subprocess.run(
                    command,
                    cwd=ROOT,
                    text=True,
                    capture_output=True,
                    timeout=timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired as error:
                remove_container(cidfile)
                raise ValueError("TLC projected graph extraction timed out") from error
        combined = process.stdout + "\n" + process.stderr
        if process.returncode != 0:
            raise ValueError("TLC projected graph extraction failed: " + combined[-2000:])
        counts = STATES_RE.search(combined)
        depth = DEPTH_RE.search(combined)
        if counts is None or depth is None:
            raise ValueError("TLC did not report an exhausted complete graph")
        states_generated, distinct_states = map(int, counts.groups())
        if distinct_states > max_states:
            raise ValueError("exhausted graph exceeds max_states")
        graph_path = work / "graph.dot"
        if not graph_path.is_file() or graph_path.stat().st_size > MAX_GRAPH_BYTES:
            raise ValueError("TLC DOT graph is missing or truncated by size policy")
        raw_graph = parse_dot_graph(graph_path.read_text(encoding="utf-8"))
        if len(raw_graph.states) != distinct_states:
            raise ValueError("TLC DOT node count differs from exhausted distinct-state count")
        projected = project_graph(raw_graph, contract["variables"])
        traces = enumerate_positive_traces(
            raw_graph,
            projected,
            count=trace_count,
            max_depth=max_depth,
        )

    payload = {
        "schema_version": "1.0",
        "artifact_kind": "bounded_projected_trace_basis",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": task_id,
        "projection": {
            "variables": contract["variables"],
            "auxiliary_state_semantics": "exhaust_full_graph_then_existentially_merge_projection",
        },
        "determinism": {
            "seed": SEED,
            "fingerprint_polynomial_index": FP_INDEX,
            "workers": 1,
            "trace_order": "breadth_first_sorted_action_target",
        },
        "limits": {
            "timeout_seconds": timeout_seconds,
            "max_raw_states": max_states,
            "max_graph_bytes": MAX_GRAPH_BYTES,
            "requested_positive_traces": trace_count,
            "max_trace_depth": max_depth,
            "fail_closed_on_timeout_or_truncation": True,
        },
        "provenance": {
            "extractor": {
                "path": "src/tla_dataset_curator/evidence/extract_projected_trace_basis.py",
                "sha256": sha256((ROOT / "src/tla_dataset_curator/evidence/extract_projected_trace_basis.py").read_bytes()),
                "projection_library_path": "src/tla_agent_bench/projected_trace_basis.py",
                "projection_library_sha256": sha256(
                    (ROOT / "src/tla_agent_bench/projected_trace_basis.py").read_bytes()
                ),
            },
            "manifest": {
                "path": (package / "task.yaml").relative_to(ROOT).as_posix(),
                "sha256": sha256(manifest_content),
            },
            "semantic_contract": {
                "path": (package / "analysis/semantic-validation/contract.yaml")
                .relative_to(ROOT)
                .as_posix(),
                "sha256": sha256(contract_content),
            },
            "semantic_small_config": {
                "path": (package / "analysis/semantic-validation/config.cfg")
                .relative_to(ROOT)
                .as_posix(),
                "sha256": sha256(config_content),
            },
            "finite_evaluation_dossier": {
                "path": (package / "finite-evaluation-dossier.yaml")
                .relative_to(ROOT)
                .as_posix(),
                "sha256": sha256(dossier_content),
            },
            "source_modules": sorted(source_hashes, key=lambda item: item["path"]),
            "toolchain": toolchain,
        },
        "exhaustion": {
            "states_generated": states_generated,
            "distinct_raw_states": distinct_states,
            "search_depth": int(depth.group(1)),
            "states_left_on_queue": 0,
        },
        "projected_graph": {
            key: value for key, value in projected.items() if key != "raw_to_projected"
        },
        "positive_traces": traces,
        "trace_shortfall": max(0, trace_count - len(traces)),
        "claims": {
            "machine_extracted_from_exhausted_upstream_graph": True,
            "unbounded_completeness": False,
            "official_benchmark_pass": None,
        },
    }
    rendered = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if output.is_absolute():
        destination = output
    else:
        destination = ROOT / output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(rendered, encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task_id")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trace-count", type=int, default=20)
    parser.add_argument("--max-depth", type=int, default=12)
    parser.add_argument("--max-states", type=int, default=10_000)
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--image", default=IMAGE)
    args = parser.parse_args()
    extract(
        args.task_id,
        output=args.output,
        trace_count=args.trace_count,
        max_depth=args.max_depth,
        max_states=args.max_states,
        timeout_seconds=args.timeout_seconds,
        image=args.image,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
