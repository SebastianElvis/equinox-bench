"""One resource profile for official scoring and its suitability controls."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import ConfigDict

from .models import StrictModel


class ScoredEvaluatorProfile(StrictModel):
    """The fixed resource limits that affect behavior comparison."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    behavior_timeout_seconds: Literal[600] = 600
    workers: Literal[8] = 8
    container_cpus: Literal[8] = 8
    container_memory_gb: Literal[16] = 16
    java_heap_gb: Literal[12] = 12
    max_graph_bytes: Literal[536870912] = 512 * 1024 * 1024
    max_product_states: Literal[1000000] = 1_000_000


SCORED_EVALUATOR_PROFILE = ScoredEvaluatorProfile()

# TLA+ Tools 1.7.4. The evaluator image fetches this exact JAR.
SCORED_TLAPLUS_JAR_SHA256 = (
    "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
)


def scored_profile_sha256() -> str:
    """Return the digest of the canonical profile record."""

    encoded = json.dumps(
        SCORED_EVALUATOR_PROFILE.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def evaluator_code_sha256(repository: Path) -> str:
    """Digest the Python code that builds and evaluates behavior graphs."""

    repository = repository.resolve()
    roots = (repository / "src/tla_toolkit", repository / "src/tla_agent_bench")
    files = sorted(
        [
            path
            for root in roots
            for path in root.rglob("*.py")
            if path.is_file()
        ]
        + [
            repository / "docker/Dockerfile",
            repository / "docker/compose.yaml",
            repository / "src/tla_toolkit/java/SanySemantics.java",
            repository / "pyproject.toml",
            repository / "scripts/build-evaluator-image",
            repository / "uv.lock",
        ]
    )
    files = [path for path in files if path.is_file()]
    if not files:
        raise ValueError("evaluator source files are missing")
    digest = hashlib.sha256()
    for path in files:
        relative = path.relative_to(repository).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()
