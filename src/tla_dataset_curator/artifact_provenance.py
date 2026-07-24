from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from tla_agent_bench.io import load_model
from tla_agent_bench.models import ArtifactFile, ArtifactProvenance


def _resolve_local_file(root: Path, artifact: ArtifactFile) -> Path:
    resolved_root = root.resolve()
    resolved_file = (resolved_root / artifact.path).resolve()
    try:
        resolved_file.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"artifact path escapes task root: {artifact.path}") from exc
    if not resolved_file.is_file():
        raise ValueError(f"artifact file does not exist: {artifact.path}")
    return resolved_file


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_artifact_provenance(
    manifest_path: Path,
    *,
    task_root: Path | None = None,
) -> tuple[ArtifactProvenance, dict[str, Any]]:
    """Validate an artifact manifest and its declared local file hashes."""

    provenance = load_model(manifest_path, ArtifactProvenance)
    root = task_root if task_root is not None else manifest_path.parent
    files = [provenance.root_module, *provenance.dependencies]
    for artifact in files:
        actual = _sha256(_resolve_local_file(root, artifact))
        if actual != artifact.sha256:
            raise ValueError(
                f"SHA-256 mismatch for {artifact.path}: "
                f"expected {artifact.sha256}, got {actual}"
            )
    return provenance, {
        "valid": True,
        "task_id": provenance.task_id,
        "derivation": provenance.derivation.value,
        "files_verified": len(files),
        "intake_ready": provenance.readiness.intake.value == "ready",
        "release_ready": provenance.readiness.release.value == "ready",
    }
