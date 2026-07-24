from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from tla_dataset_curator.artifact_provenance import validate_artifact_provenance
from tla_dataset_curator.cli import main


COMMIT = "0123456789abcdef0123456789abcdef01234567"


def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _write_manifest(
    root: Path,
    *,
    derivation: str = "verbatim",
    transform: dict[str, object] | None = None,
    license_verified: bool = True,
    release: str = "ready",
) -> Path:
    module = b"---- MODULE Protocol ----\n====\n"
    dependency = b"---- MODULE Messages ----\n====\n"
    (root / "Protocol.tla").write_bytes(module)
    (root / "Messages.tla").write_bytes(dependency)
    payload = {
        "schema_version": "1.0",
        "task_id": "protocol-task",
        "repository": "https://github.com/example/protocol",
        "commit": COMMIT,
        "license": "Apache-2.0",
        "license_verified": license_verified,
        "root_module": {"path": "Protocol.tla", "sha256": _digest(module)},
        "dependencies": [{"path": "Messages.tla", "sha256": _digest(dependency)}],
        "derivation": derivation,
        "readiness": {
            "intake": "ready",
            "release": release,
            "notes": "",
        },
    }
    if transform is not None:
        payload["transform"] = transform
    manifest = root / "artifact-provenance.yaml"
    manifest.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    return manifest


def test_validates_verbatim_artifact_and_hashes(tmp_path: Path) -> None:
    manifest = _write_manifest(tmp_path)

    provenance, result = validate_artifact_provenance(manifest)

    assert provenance.task_id == "protocol-task"
    assert result == {
        "valid": True,
        "task_id": "protocol-task",
        "derivation": "verbatim",
        "files_verified": 2,
        "intake_ready": True,
        "release_ready": True,
    }


def test_accepts_declared_deterministic_mechanical_transform(tmp_path: Path) -> None:
    manifest = _write_manifest(
        tmp_path,
        derivation="mechanical_transform",
        transform={
            "name": "namespace-alpha-rename",
            "description": "Rename identifiers using a fixed mapping.",
            "tool_version": "renamer/1",
            "deterministic": True,
        },
    )

    provenance, _ = validate_artifact_provenance(manifest)

    assert provenance.transform is not None
    assert provenance.transform.name == "namespace-alpha-rename"


@pytest.mark.parametrize("derivation", ["new_oracle", "curator_authored", "semantic_variant"])
def test_rejects_authored_or_variant_derivations(
    tmp_path: Path, derivation: str
) -> None:
    manifest = _write_manifest(tmp_path, derivation=derivation)

    with pytest.raises(ValidationError):
        validate_artifact_provenance(manifest)


def test_rejects_missing_transform_declaration(tmp_path: Path) -> None:
    manifest = _write_manifest(tmp_path, derivation="mechanical_transform")

    with pytest.raises(ValidationError, match="require a transform declaration"):
        validate_artifact_provenance(manifest)


def test_rejects_nondeterministic_transform(tmp_path: Path) -> None:
    manifest = _write_manifest(
        tmp_path,
        derivation="mechanical_transform",
        transform={
            "name": "manual-edit",
            "description": "An unrepeatable edit.",
            "tool_version": "human",
            "deterministic": False,
        },
    )

    with pytest.raises(ValidationError, match="must be deterministic"):
        validate_artifact_provenance(manifest)


def test_rejects_hash_mismatch(tmp_path: Path) -> None:
    manifest = _write_manifest(tmp_path)
    (tmp_path / "Protocol.tla").write_text("changed", encoding="utf-8")

    with pytest.raises(ValueError, match="SHA-256 mismatch for Protocol.tla"):
        validate_artifact_provenance(manifest)


def test_release_ready_requires_verified_license(tmp_path: Path) -> None:
    manifest = _write_manifest(tmp_path, license_verified=False)

    with pytest.raises(ValidationError, match="verified license"):
        validate_artifact_provenance(manifest)


def test_intake_only_artifact_can_have_unverified_license(tmp_path: Path) -> None:
    manifest = _write_manifest(
        tmp_path,
        license_verified=False,
        release="blocked",
    )

    _, result = validate_artifact_provenance(manifest)

    assert result["intake_ready"] is True
    assert result["release_ready"] is False


def test_rejects_symlink_escape(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.tla"
    outside.write_text("outside", encoding="utf-8")
    manifest = _write_manifest(tmp_path)
    (tmp_path / "Protocol.tla").unlink()
    (tmp_path / "Protocol.tla").symlink_to(outside)

    with pytest.raises(ValueError, match="escapes task root"):
        validate_artifact_provenance(manifest)


def test_validate_provenance_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    manifest = _write_manifest(tmp_path)

    exit_code = main(["validate-provenance", str(manifest)])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert '"files_verified": 2' in output
    assert '"release_ready": true' in output
