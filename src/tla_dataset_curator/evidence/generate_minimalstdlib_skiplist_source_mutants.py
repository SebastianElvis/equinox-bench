#!/usr/bin/env python3
"""Build machine-distinguished mutants of the pinned skip-list model.

The generator changes one small source token at a time. It uses the exact
committed finite configuration and discards every mutant that does not finish
TLC or lacks a reachable projected-edge difference from the exact graph.
Mutated TLA+ modules exist only in temporary directories.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/tlaplus/lockfree_skiplist/LockfreeSkiplist.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
CONTRACT = PACKAGE / "analysis/semantic-validation/contract.yaml"
EXACT_GRAPH = PACKAGE / "projected-trace-basis.json"
DEFAULT_OUTPUT = PACKAGE / "source-mutant-suite.json"
PINNED_IMAGE_ID = "sha256:77ca0d1d8ae814dc1f5e2331cde6915e068b1477162a7017487979a2f2b5a30a"


def _load_shared_generator():
    path = ROOT / "src/tla_dataset_curator/evidence/generate_source_mutant_suite.py"
    spec = importlib.util.spec_from_file_location("source_mutant_shared", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


SHARED = _load_shared_generator()


@dataclass(frozen=True)
class Mutation:
    mutation_id: str
    mutation_type: str
    start: int
    original: str
    replacement: str
    line: int
    occurrence: int


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def committed(path: Path) -> bytes:
    relative = path.relative_to(ROOT).as_posix()
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    if not path.is_file() or path.read_bytes() != result.stdout:
        raise ValueError(f"committed input has worktree drift: {relative}")
    return result.stdout


def _code_spans(source: str) -> list[tuple[int, int]]:
    """Return non-comment line prefixes suitable for small mutations."""
    spans: list[tuple[int, int]] = []
    offset = 0
    block_depth = 0
    for line in source.splitlines(keepends=True):
        index = 0
        code_end = len(line)
        while index < len(line):
            if block_depth:
                opening = line.find("(*", index)
                closing = line.find("*)", index)
                if closing < 0:
                    index = len(line)
                    break
                if 0 <= opening < closing:
                    block_depth += 1
                    index = opening + 2
                else:
                    block_depth -= 1
                    index = closing + 2
                continue
            line_comment = line.find(r"\*", index)
            opening = line.find("(*", index)
            if line_comment >= 0 and (opening < 0 or line_comment < opening):
                code_end = line_comment
                break
            if opening >= 0:
                if opening > index:
                    spans.append((offset + index, offset + opening))
                block_depth = 1
                index = opening + 2
                continue
            code_end = len(line)
            break
        if not block_depth and index < code_end:
            spans.append((offset + index, offset + code_end))
        offset += len(line)
    return [(start, end) for start, end in spans if source[start:end].strip()]


def enumerate_mutations(source: str) -> list[Mutation]:
    """Enumerate deterministic one-token or one-operator source mutations."""
    rules: tuple[tuple[str, re.Pattern[str], Any], ...] = (
        ("strict_upper_boundary", re.compile(r"<="), lambda _value: "<"),
        ("strict_lower_boundary", re.compile(r">="), lambda _value: ">"),
        ("positive_increment_delta", re.compile(r"\+\s*1\b"), lambda _value: "+ 2"),
        ("positive_decrement_delta", re.compile(r"-\s*1\b"), lambda _value: "- 2"),
        ("membership_negation", re.compile(r"\\notin\b"), lambda _value: r"\in"),
        ("set_union_to_difference", re.compile(r"\\cup\b"), lambda _value: "\\"),
        ("boolean_literal_flip", re.compile(r"\b(?:TRUE|FALSE)\b"), lambda value: "FALSE" if value == "TRUE" else "TRUE"),
        ("membership_positive", re.compile(r"\\in\b"), lambda _value: r"\notin"),
        ("inequality_flip", re.compile(r"#"), lambda _value: "="),
        ("equality_flip", re.compile(r"(?<![<>=])=(?!=)"), lambda _value: "#"),
    )
    candidates: list[tuple[int, int, str, str, str]] = []
    for span_start, span_end in _code_spans(source):
        text = source[span_start:span_end]
        for rule_index, (mutation_type, pattern, replacement) in enumerate(rules):
            for match in pattern.finditer(text):
                original = match.group(0)
                candidates.append(
                    (rule_index, span_start + match.start(), mutation_type, original, replacement(original))
                )
    # Helper and transition definitions are the semantic mutation surface.
    # Other executable definitions remain available as a deterministic
    # fallback after this range.
    candidates.sort(
        key=lambda item: (
            0 if 129 <= source.count("\n", 0, item[1]) + 1 <= 544 else 1,
            item[0], item[1], item[2], item[3], item[4],
        )
    )
    output: list[Mutation] = []
    counts: dict[str, int] = {}
    for _rule_index, start, mutation_type, original, replacement in candidates:
        counts[mutation_type] = counts.get(mutation_type, 0) + 1
        occurrence = counts[mutation_type]
        output.append(
            Mutation(
                mutation_id=f"{mutation_type}-{occurrence:03d}",
                mutation_type=mutation_type,
                start=start,
                original=original,
                replacement=replacement,
                line=source.count("\n", 0, start) + 1,
                occurrence=occurrence,
            )
        )
    return output


def apply_mutation(source: str, mutation: Mutation) -> str:
    end = mutation.start + len(mutation.original)
    if source[mutation.start:end] != mutation.original:
        raise ValueError("mutation anchor no longer matches source")
    return source[:mutation.start] + mutation.replacement + source[end:]


def _validate_toolchain(image: str) -> tuple[str, str]:
    inspected = subprocess.run(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"],
        text=True,
        capture_output=True,
        check=True,
    ).stdout.strip()
    if inspected != PINNED_IMAGE_ID:
        raise ValueError("mutant image differs from the pinned exact-graph image")
    jar = subprocess.run(
        [
            "docker", "run", "--rm", "--network", "none", "--entrypoint", "sha256sum",
            image, "/opt/tla/tla2tools.jar",
        ],
        text=True,
        capture_output=True,
        check=True,
    ).stdout.split()[0]
    if jar != SHARED.TLAPLUS_TOOLS_SHA256:
        raise ValueError("mutant image has the wrong TLA+ Tools JAR")
    return inspected, jar


def run_mutant(
    *, source: str, contract: dict[str, Any], config: bytes, image: str, timeout: int
) -> tuple[dict[str, Any], dict[str, int]]:
    """Exhaust one graph without TLC's costly periodic snapshot mode."""
    with tempfile.TemporaryDirectory(prefix="skiplist-mutant-") as raw:
        work = Path(raw)
        (work / f"{contract['oracle_module']}.tla").write_text(source, encoding="utf-8")
        (work / "MutantGraph.tla").write_text(SHARED.wrapper(contract), encoding="utf-8")
        (work / "MutantGraph.cfg").write_bytes(
            config + (b"\n" if config and not config.endswith(b"\n") else b"")
            + b"INIT TraceInit\nNEXT TraceNext\nCHECK_DEADLOCK FALSE\n"
        )
        cidfile = work / "container.cid"
        command = [
            "docker", "run", "--rm", "--cidfile", str(cidfile), "--network", "none",
            "--cpus", "8", "--memory", "16g", "--entrypoint", "java",
            "-v", f"{work}:/work", "-w", "/work", image,
            "-cp", "/opt/tla/tla2tools.jar", "tlc2.TLC", "-cleanup",
            "-workers", str(SHARED.WORKERS), "-fp", str(SHARED.FP_INDEX),
            "-seed", str(SHARED.SEED), "-deadlock", "-config", "MutantGraph.cfg",
            "-dump", "dot,actionlabels", "graph.dot", "MutantGraph",
        ]
        try:
            process = subprocess.run(
                command, cwd=ROOT, text=True, capture_output=True, timeout=timeout
            )
        except subprocess.TimeoutExpired as error:
            if cidfile.is_file():
                subprocess.run(
                    ["docker", "rm", "-f", cidfile.read_text().strip()], capture_output=True
                )
            raise ValueError("mutant TLC execution timed out") from error
        combined = process.stdout + "\n" + process.stderr
        if process.returncode != 0:
            raise ValueError("mutant TLC execution failed")
        counts = SHARED.STATES_RE.search(combined)
        depth = SHARED.DEPTH_RE.search(combined)
        if counts is None or depth is None:
            raise ValueError("mutant TLC did not exhaust its graph")
        generated, distinct = map(int, counts.groups())
        graph_path = work / "graph.dot"
        if not graph_path.is_file() or graph_path.stat().st_size > SHARED.MAX_GRAPH_BYTES:
            raise ValueError("mutant graph is missing or exceeds the size limit")
        graph = SHARED.parse_dot_graph(graph_path.read_text(encoding="utf-8"))
        if len(graph.states) != distinct:
            raise ValueError("mutant graph node count differs from TLC output")
        projected = SHARED.project_graph(graph, contract["variables"])
        return projected, {
            "states_generated": generated,
            "distinct_states": distinct,
            "search_depth": int(depth.group(1)),
        }


def generate(
    *, output: Path, count: int, discovery_timeout: int, validation_timeout: int, image: str
) -> dict[str, Any]:
    if count < 12:
        raise ValueError("the retained suite must contain at least 12 mutants")
    source_bytes = committed(SOURCE)
    config_bytes = committed(CONFIG)
    contract_bytes = committed(CONTRACT)
    exact_bytes = committed(EXACT_GRAPH)
    source = source_bytes.decode("utf-8")
    contract = yaml.safe_load(contract_bytes)
    exact = json.loads(exact_bytes)["projected_graph"]
    image_id, jar = _validate_toolchain(image)

    retained: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    with SHARED.exclusive_host_probe_lock():
        for mutation in enumerate_mutations(source):
            print(f"discover {mutation.mutation_id}", file=sys.stderr, flush=True)
            mutant_source = apply_mutation(source, mutation)
            try:
                graph, execution = run_mutant(
                    source=mutant_source,
                    contract=contract,
                    config=config_bytes,
                    image=image,
                    timeout=discovery_timeout,
                )
                witness = SHARED.distinguish(exact, graph)
                if witness is None:
                    raise ValueError("mutant projected graph is equivalent to the exact graph")
            except ValueError as error:
                rejected.append({"mutation_id": mutation.mutation_id, "reason": str(error)})
                print(f"reject {mutation.mutation_id}: {error}", file=sys.stderr, flush=True)
                continue
            retained.append(
                {
                    "mutant_id": f"mutant-{len(retained) + 1:03d}",
                    "mutation": {
                        "mutation_id": mutation.mutation_id,
                        "type": mutation.mutation_type,
                        "source_line": mutation.line,
                        "occurrence": mutation.occurrence,
                        "original_token": mutation.original,
                        "replacement_token": mutation.replacement,
                        "mutated_source_sha256": sha256(mutant_source.encode("utf-8")),
                    },
                    "execution": execution,
                    "distinguishing_witness": witness,
                }
            )
            print(f"retain {mutation.mutation_id} ({len(retained)}/{count})", file=sys.stderr, flush=True)
            if len(retained) == count:
                break
    if len(retained) != count:
        raise ValueError(f"retained only {len(retained)} of {count} required mutants")

    # Re-run every selected source with the separately declared validation
    # limit. The artifact is written only after all validated graphs reproduce
    # the same machine witness.
    mutations_by_id = {item.mutation_id: item for item in enumerate_mutations(source)}
    with SHARED.exclusive_host_probe_lock():
        for item in retained:
            mutation = mutations_by_id[item["mutation"]["mutation_id"]]
            print(f"validate {mutation.mutation_id}", file=sys.stderr, flush=True)
            graph, execution = run_mutant(
                source=apply_mutation(source, mutation),
                contract=contract,
                config=config_bytes,
                image=image,
                timeout=validation_timeout,
            )
            witness = SHARED.distinguish(exact, graph)
            if witness is None or witness != item["distinguishing_witness"]:
                raise ValueError(f"validation did not reproduce {mutation.mutation_id}")
            if execution != item["execution"]:
                raise ValueError(f"validation counts changed for {mutation.mutation_id}")

    payload = {
        "schema_version": "1.0",
        "artifact_kind": "source_derived_projected_mutant_suite",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": TASK_ID,
        "generation": {
            "method": "deterministic_single_token_or_operator_mutation_of_pinned_upstream_tla",
            "mutation_order": "behavior_region_then_fixed_rule_priority_then_source_offset",
            "requested_retained_mutants": count,
            "retained_mutants": len(retained),
            "rejected_before_target": rejected,
            "mutated_sources_persisted": False,
            "invented_protocol_transitions": False,
            "invented_finite_scope": False,
        },
        "finite_scope": {
            "config_path": CONFIG.relative_to(ROOT).as_posix(),
            "config_sha256": sha256(config_bytes),
            "unchanged_from_exact_graph": True,
        },
        "determinism": {
            "seed": SHARED.SEED,
            "fingerprint_polynomial_index": SHARED.FP_INDEX,
            "workers": SHARED.WORKERS,
        },
        "limits": {
            "discovery_timeout_seconds": discovery_timeout,
            "retained_mutant_validation_timeout_seconds": validation_timeout,
            "max_graph_bytes": SHARED.MAX_GRAPH_BYTES,
            "network": "none",
            "cpus": 8,
            "memory": "16g",
            "fail_closed": True,
        },
        "provenance": {
            "source_path": SOURCE.relative_to(ROOT).as_posix(),
            "source_sha256": sha256(source_bytes),
            "semantic_contract_sha256": sha256(contract_bytes),
            "exact_projected_graph_path": EXACT_GRAPH.relative_to(ROOT).as_posix(),
            "exact_projected_graph_sha256": sha256(exact_bytes),
            "generator_path": "src/tla_dataset_curator/evidence/generate_minimalstdlib_skiplist_source_mutants.py",
            "shared_graph_runner_path": "src/tla_dataset_curator/evidence/generate_source_mutant_suite.py",
            "tlc_dump_mode": "dot,actionlabels_without_periodic_snapshot",
            "docker_image_id": image_id,
            "tla_tools_version": SHARED.TLAPLUS_TOOLS_VERSION,
            "tla_tools_sha256": jar,
        },
        "mutants": retained,
        "claims": {
            "all_retained_mutants_exhausted": True,
            "all_retained_mutants_non_equivalent_in_bounded_projection": True,
            "every_designated_difference_machine_checked": True,
            "unbounded_non_equivalence": False,
            "official_benchmark_pass": None,
        },
    }
    destination = output if output.is_absolute() else ROOT / output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--discovery-timeout-seconds", type=int, default=10)
    parser.add_argument("--validation-timeout-seconds", type=int, default=120)
    parser.add_argument("--image", default=PINNED_IMAGE_ID)
    args = parser.parse_args()
    generate(
        output=args.output,
        count=args.count,
        discovery_timeout=args.discovery_timeout_seconds,
        validation_timeout=args.validation_timeout_seconds,
        image=args.image,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
