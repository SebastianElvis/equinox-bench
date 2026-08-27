from __future__ import annotations

import re
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_each_external_docker_base_is_digest_pinned() -> None:
    dockerfile = (ROOT / "docker/Dockerfile").read_text(encoding="utf-8")
    external_bases = []
    for line in dockerfile.splitlines():
        match = re.match(r"FROM\s+(\S+)", line)
        if match and match.group(1) != "scratch":
            external_bases.append(match.group(1))

    assert external_bases
    assert all("@sha256:" in base for base in external_bases)


def test_evaluator_dependencies_use_one_lock_file() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    dockerfile = (ROOT / "docker/Dockerfile").read_text(encoding="utf-8")
    fetch_script = (ROOT / "scripts/fetch-wheels").read_text(encoding="utf-8")

    assert project["build-system"]["requires"] == ["hatchling==1.31.0"]
    assert project["dependency-groups"]["evaluator-build"] == [
        "hatchling==1.31.0"
    ]
    assert "COPY pyproject.toml uv.lock README.md" in dockerfile
    assert dockerfile.count("uv export --locked") == 2
    assert dockerfile.count("--require-hashes") == 2
    assert fetch_script.count("uv export --locked") == 2


def test_build_script_uses_only_the_committed_source_tree() -> None:
    script = (ROOT / "scripts/build-evaluator-image").read_text(encoding="utf-8")

    assert 'platform="linux/arm64"' in script
    assert "EVALUATOR_PLATFORM" not in script
    assert 'git rev-parse --verify "${revision}^{commit}"' in script
    assert 'git archive "$source_commit"' in script
    assert '"$context/src/tla_toolkit"' in script
    assert '"$context/src/tla_toolkit/java/SanySemantics.java"' in script
    assert './scripts/fetch-wheels "$wheels"' in script
    assert '--build-context "wheels=$wheels"' in script
    assert 'org.opencontainers.image.revision=$source_commit' in script
    assert (
        'org.tla-agent-bench.evaluator-code-sha256=$evaluator_code_sha256'
        in script
    )
