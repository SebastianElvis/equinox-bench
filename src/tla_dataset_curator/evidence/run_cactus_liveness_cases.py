#!/usr/bin/env python3
"""Validate source-defined Cactus liveness under exact fairness variants."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
TASK_ID = "cactus-double-buffer"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/tla/double_buffer/original/double_buffer.tla"
SOURCE_CONFIG = PACKAGE / "upstream/tla/double_buffer/original/double_buffer.cfg"
SEMANTIC_CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
IDENTITY = PACKAGE / "analysis/semantic-validation/identity.yaml"
SCRIPT = Path(__file__).resolve()
TOOL_SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def rename_solution(source: str) -> str:
    rewritten, count = re.subn(
        r"(----+\s*MODULE\s+)[A-Za-z][A-Za-z0-9_]*(\s*----+)",
        r"\1Solution\2",
        source,
        count=1,
    )
    if count != 1:
        raise ValueError("source has no unique outer module header")
    return rewritten


def wrapper() -> str:
    return "\n".join(
        [
            "---------------- MODULE CactusLivenessCases ----------------",
            "EXTENDS Solution",
            "",
            "NoFairSpec == Init /\\ [][Next]_vars",
            "ReaderFairSpec == NoFairSpec /\\ WF_vars(reader)",
            "WriterFairSpec == NoFairSpec /\\ WF_vars(writer)",
            "",
            "==============================================================",
            "",
        ]
    )


def image_attestation(image: str) -> dict[str, str]:
    inspected = subprocess.run(
        ["docker", "image", "inspect", image, "--format", "{{.Id}}"],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    ).stdout.strip()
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
    ).stdout.split()[0]
    if jar != TOOL_SHA256:
        raise ValueError("Docker image has the wrong TLA+ Tools JAR")
    return {"docker_image": image, "docker_image_id": inspected, "tla_tools_sha256": jar}


def run(image: str, timeout_seconds: int) -> dict[str, Any]:
    source_content = SOURCE.read_bytes()
    source_config_content = SOURCE_CONFIG.read_bytes()
    semantic_config_content = SEMANTIC_CONFIG.read_bytes()
    identity_content = IDENTITY.read_bytes()
    identity = json.loads(identity_content)
    identity_records = identity.get("tasks", [])
    if (
        identity.get("execution", {}).get("audited_exact_config_semantics") is not True
        or len(identity_records) != 1
        or identity_records[0].get("task_id") != TASK_ID
        or identity_records[0].get("semantic_pass") is not True
        or identity_records[0].get("source_sha256") != sha256(source_content)
    ):
        raise ValueError("task-local exact source identity is invalid")
    source_text = source_content.decode("utf-8")
    required_fragments = [
        "Spec == /\\ Init /\\ [][Next]_vars",
        "/\\ WF_vars(reader)",
        "/\\ WF_vars(writer)",
        "Termination == <>(\\A self \\in ProcSet: pc[self] = \"Done\")",
    ]
    if any(fragment not in source_text for fragment in required_fragments):
        raise ValueError("pinned source fairness or liveness operators differ")
    cases = [
        ("fair", "Spec", "pass"),
        ("no-fairness", "NoFairSpec", "temporal_counterexample"),
        ("reader-only", "ReaderFairSpec", "temporal_counterexample"),
        ("writer-only", "WriterFairSpec", "temporal_counterexample"),
    ]
    attestation = image_attestation(image)
    results = []
    with tempfile.TemporaryDirectory(prefix="cactus-liveness-") as raw:
        work = Path(raw)
        (work / "Solution.tla").write_text(rename_solution(source_text), encoding="utf-8")
        (work / "CactusLivenessCases.tla").write_text(wrapper(), encoding="utf-8")
        for case_id, specification, expected in cases:
            config = (
                semantic_config_content.decode("utf-8").rstrip()
                + f"\n\nSPECIFICATION {specification}\nPROPERTY Termination\n"
            )
            config_name = f"{case_id}.cfg"
            (work / config_name).write_text(config, encoding="utf-8")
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
                "--entrypoint",
                "java",
                "-v",
                f"{work}:/work",
                "-w",
                "/work",
                image,
                "-cp",
                "/opt/tla/tla2tools.jar",
                "tlc2.TLC",
                "-cleanup",
                "-workers",
                "1",
                "-deadlock",
                "-config",
                config_name,
                "CactusLivenessCases",
            ]
            started = time.monotonic()
            try:
                process = subprocess.run(
                    command,
                    cwd=ROOT,
                    text=True,
                    capture_output=True,
                    timeout=timeout_seconds,
                    check=False,
                )
                timed_out = False
            except subprocess.TimeoutExpired as error:
                process = error
                timed_out = True
            stdout = process.stdout or ""
            stderr = process.stderr or ""
            output = stdout + "\n" + stderr
            exit_code = None if timed_out else process.returncode
            temporal = "Temporal properties were violated" in output
            verdict = (
                "timeout"
                if timed_out
                else "pass"
                if exit_code == 0
                else "temporal_counterexample"
                if temporal
                else "infrastructure_error"
            )
            results.append(
                {
                    "case_id": case_id,
                    "specification": specification,
                    "property": "Termination",
                    "fairness": {
                        "reader": specification in {"Spec", "ReaderFairSpec"},
                        "writer": specification in {"Spec", "WriterFairSpec"},
                    },
                    "expected": expected,
                    "verdict": verdict,
                    "passed": verdict == expected,
                    "exit_code": exit_code,
                    "timed_out": timed_out,
                    "duration_seconds": round(time.monotonic() - started, 3),
                    "counterexample_kind": "lasso" if temporal else None,
                    "stdout_tail": stdout[-4000:],
                    "stderr_tail": stderr[-2000:],
                }
            )
    return {
        "schema_version": "1.0",
        "artifact_kind": "source_defined_liveness_fairness_audit",
        "diagnostic_only": True,
        "official_pass": None,
        "task_id": TASK_ID,
        "provenance": {
            "generator": {
                "path": SCRIPT.relative_to(ROOT).as_posix(),
                "sha256": sha256(SCRIPT.read_bytes()),
            },
            "source": {"path": SOURCE.relative_to(ROOT).as_posix(), "sha256": sha256(source_content)},
            "source_config": {
                "path": SOURCE_CONFIG.relative_to(ROOT).as_posix(),
                "sha256": sha256(source_config_content),
            },
            "semantic_config": {
                "path": SEMANTIC_CONFIG.relative_to(ROOT).as_posix(),
                "sha256": sha256(semantic_config_content),
            },
            "exact_source_identity": {
                "path": IDENTITY.relative_to(ROOT).as_posix(),
                "sha256": sha256(identity_content),
            },
            "toolchain": attestation,
        },
        "policy": {
            "transition_relation_changed": False,
            "finite_scope_changed": False,
            "fairness_variants_only": True,
            "source_defined_property_only": True,
            "candidate_identity": "reversible_header_only_exact_source",
        },
        "cases": results,
        "summary": {
            "case_count": len(results),
            "passed_count": sum(item["passed"] for item in results),
            "all_expected_verdicts_observed": all(item["passed"] for item in results),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        current = json.loads(args.output.read_text(encoding="utf-8"))
        refs = current.get("provenance", {})
        for name in (
            "generator",
            "source",
            "source_config",
            "semantic_config",
            "exact_source_identity",
        ):
            ref = refs.get(name, {})
            local = ROOT / ref.get("path", "")
            if not local.is_file() or sha256(local.read_bytes()) != ref.get("sha256"):
                raise SystemExit(f"stale liveness provenance: {name}")
        if current.get("summary", {}).get("all_expected_verdicts_observed") is not True:
            raise SystemExit("liveness audit does not contain all expected verdicts")
        return 0
    payload = run(args.image, args.timeout_seconds)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0 if payload["summary"]["all_expected_verdicts_observed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
