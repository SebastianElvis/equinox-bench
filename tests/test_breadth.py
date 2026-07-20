from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.breadth import (
    BreadthStatus,
    BreadthTask,
    dependency_closure,
    import_breadth_task,
    validate_breadth_task,
)
from tla_agent_bench.cli import main


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _payload(commit: str, *, status: str = "inventoried") -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "task_id": "sample-protocol",
        "domain": "distributed",
        "category": "consensus",
        "source": {
            "repository": "https://github.com/example/protocol",
            "commit": commit,
            "root": "spec/Protocol.tla",
            "configs": ["spec/Protocol.cfg"],
            "documents": ["spec/README.md"],
            "module_search_paths": [],
            "license": {
                "identifier": "Apache-2.0",
                "url": f"https://github.com/example/protocol/blob/{commit}/LICENSE",
                "upstream_path": "LICENSE",
            },
        },
        "local_files": [],
        "prompt_path": "prompt.md",
        "status": status,
        "notes": "",
    }


def _git(*args: str, cwd: Path) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _checkout(tmp_path: Path) -> tuple[Path, str]:
    checkout = tmp_path / "checkout"
    (checkout / "spec").mkdir(parents=True)
    (checkout / "spec" / "Protocol.tla").write_bytes(
        b"---- MODULE Protocol ----\nEXTENDS Naturals, Helper\n"
        b"Other == INSTANCE Nested\n====\n"
    )
    (checkout / "spec" / "Helper.tla").write_bytes(
        b"---- MODULE Helper ----\n====\n"
    )
    (checkout / "spec" / "Nested.tla").write_bytes(
        b"---- MODULE Nested ----\n====\n"
    )
    (checkout / "spec" / "Protocol.cfg").write_text(
        "SPECIFICATION Spec\n", encoding="utf-8"
    )
    (checkout / "spec" / "README.md").write_text("Protocol prose.\n", encoding="utf-8")
    (checkout / "LICENSE").write_text("Apache License\n", encoding="utf-8")
    _git("init", "-q", cwd=checkout)
    _git("config", "user.email", "tests@example.com", cwd=checkout)
    _git("config", "user.name", "Tests", cwd=checkout)
    _git("add", ".", cwd=checkout)
    _git("commit", "-q", "--no-gpg-sign", "-m", "fixture", cwd=checkout)
    return checkout, _git("rev-parse", "HEAD", cwd=checkout)


def test_inventory_accepts_source_without_local_copy(tmp_path: Path) -> None:
    payload = _payload("0" * 40)
    manifest = tmp_path / "breadth-task.yaml"
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")

    task, result = validate_breadth_task(manifest)

    assert task.status.value == "inventoried"
    assert result["files_verified"] == 0
    assert result["prompt_verified"] is False


def test_import_requires_all_declared_files() -> None:
    payload = _payload("0" * 40, status="imported")

    with pytest.raises(ValidationError, match="missing declared upstream files"):
        BreadthTask.model_validate(payload)


def test_dependency_closure_skips_standard_modules(tmp_path: Path) -> None:
    checkout, _ = _checkout(tmp_path)

    closure = dependency_closure(checkout, "spec/Protocol.tla")

    assert [path.name for path in closure] == [
        "Helper.tla",
        "Nested.tla",
        "Protocol.tla",
    ]


def test_dependency_scanner_ignores_comments_and_strings(tmp_path: Path) -> None:
    checkout, _ = _checkout(tmp_path)
    root = checkout / "spec" / "Protocol.tla"
    root.write_text(
        '---- MODULE Protocol ----\nEXTENDS Naturals, Helper \\* Ghost\n'
        'Text == "INSTANCE Phantom"\n(* INSTANCE Specter *)\n====\n',
        encoding="utf-8",
    )

    closure = dependency_closure(checkout, "spec/Protocol.tla")

    assert [path.name for path in closure] == ["Helper.tla", "Protocol.tla"]


def test_importer_copies_dependency_closure_verbatim(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"

    task, result = import_breadth_task(inventory, checkout=checkout, output=output)

    assert result["files_verified"] == 6
    assert task.status.value == "imported"
    for item in task.local_files:
        assert (output / item.local_path).read_bytes() == (
            checkout / item.upstream_path
        ).read_bytes()
        assert item.sha256 == _sha((checkout / item.upstream_path).read_bytes())


def test_importer_rejects_checkout_at_wrong_commit(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(
        yaml.safe_dump(_payload("f" * len(commit))),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="checkout commit mismatch"):
        import_breadth_task(
            inventory,
            checkout=checkout,
            output=tmp_path / "package",
        )


def test_validator_rejects_changed_imported_file(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"
    import_breadth_task(inventory, checkout=checkout, output=output)
    (output / "upstream/spec/Protocol.tla").write_text("changed", encoding="utf-8")

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        validate_breadth_task(output / "breadth-task.yaml")


def test_prompt_ready_requires_prompt_file(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"
    task, _ = import_breadth_task(inventory, checkout=checkout, output=output)
    updated = task.model_copy(update={"status": BreadthStatus.PROMPT_READY})
    manifest = output / "breadth-task.yaml"
    manifest.write_text(
        yaml.safe_dump(updated.model_dump(mode="json")),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="prompt does not exist"):
        validate_breadth_task(manifest)


def test_validate_breadth_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    payload = _payload("0" * 40)
    manifest = tmp_path / "breadth-task.yaml"
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")

    exit_code = main(["validate-breadth-task", str(manifest)])

    assert exit_code == 0
    assert '"status": "inventoried"' in capsys.readouterr().out
