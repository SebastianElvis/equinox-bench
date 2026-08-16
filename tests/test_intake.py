from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.intake import import_task_source, validate_intake_task
from tla_agent_bench.tla.modules import (
    STANDARD_MODULES,
    config_entry_module,
    dependency_closure,
    stage1_input_digests,
)
from tla_agent_bench.cli import main
from tla_agent_bench.models import TaskSpec


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _payload(
    commit: str, *, curator_status: str = "inventoried"
) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "task_id": "sample-protocol",
        "prompt_version": "1.0",
        "split": "unassigned",
        "domain": "distributed",
        "category": "consensus_smr",
        "source_record": {
            "source_id": "example-protocol",
            "lineage": "sample-protocol",
            "repository": "https://github.com/example/protocol",
            "commit": commit,
            "root": "spec/Protocol.tla",
            "configs": ["spec/Protocol.cfg"],
            "documents": ["spec/README.md"],
            "module_search_paths": [],
            "license": {
                "identifier": "Apache-2.0",
                "url": f"https://github.com/example/protocol/blob/{commit}/LICENSE",
                "source_path": "LICENSE",
            },
        },
        "local_files": [],
        "prompt_path": "task-input/prompt.md",
        "curator_status": curator_status,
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


def test_dependency_closure_treats_nested_module_as_local(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / "Outer.tla").write_text(
        "---- MODULE Outer ----\n"
        "NestedInstance == INSTANCE Inner\n"
        "---------------- MODULE Inner ----------------\n"
        "Value == 1\n"
        "=============================================================\n",
        encoding="utf-8",
    )

    assert dependency_closure(checkout, "Outer.tla") == [
        (checkout / "Outer.tla").resolve()
    ]


def test_dependency_closure_rejects_concatenated_module_as_dependency(
    tmp_path: Path,
) -> None:
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / "Outer.tla").write_text(
        "---- MODULE Outer ----\n"
        "EXTENDS Later\n"
        "====\n"
        "---- MODULE Later ----\n"
        "Value == 1\n"
        "====\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="cannot resolve imported module 'Later'"):
        dependency_closure(checkout, "Outer.tla")


def _external_checkout(tmp_path: Path) -> tuple[Path, str]:
    checkout = tmp_path / "external-checkout"
    (checkout / "modules").mkdir(parents=True)
    (checkout / "modules" / "CommunityHelper.tla").write_text(
        "---- MODULE CommunityHelper ----\n"
        "EXTENDS FiniteSets\n"
        "HelperValue == 1\n"
        "====\n",
        encoding="utf-8",
    )
    (checkout / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    _git("init", "-q", cwd=checkout)
    _git("config", "user.email", "tests@example.com", cwd=checkout)
    _git("config", "user.name", "Tests", cwd=checkout)
    _git("add", ".", cwd=checkout)
    _git("commit", "-q", "--no-gpg-sign", "-m", "fixture", cwd=checkout)
    return checkout, _git("rev-parse", "HEAD", cwd=checkout)


def _with_external(
    payload: dict[str, object], commit: str
) -> dict[str, object]:
    source = payload["source_record"]
    assert isinstance(source, dict)
    source["external_sources"] = [
        {
            "source_id": "community-modules",
            "repository": "https://github.com/tlaplus/CommunityModules",
            "commit": commit,
            "modules": ["modules/CommunityHelper.tla"],
            "license": {
                "identifier": "MIT",
                "url": (
                    "https://github.com/tlaplus/CommunityModules/blob/"
                    f"{commit}/LICENSE"
                ),
                "source_path": "LICENSE",
            },
        }
    ]
    return payload


def test_inventory_accepts_source_without_local_copy(tmp_path: Path) -> None:
    payload = _payload("0" * 40)
    manifest = tmp_path / "hidden-eval-data/manifest.yaml"
    manifest.parent.mkdir()
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")

    task, result = validate_intake_task(manifest)

    assert task.curator_status == "inventoried"
    assert result["files_verified"] == 0
    assert result["prompt_verified"] is False


def test_inventory_accepts_source_declared_deadlock_setting() -> None:
    payload = _payload("0" * 40)
    source = payload["source_record"]
    assert isinstance(source, dict)
    source["tlc"] = {
        "check_deadlocks": False,
        "record": {
            "path": "spec/README.md",
            "line_start": 1,
            "line_end": 1,
        },
    }

    task = TaskSpec.model_validate(payload)

    assert task.source_record.check_deadlocks is False


def test_disabling_deadlock_check_requires_upstream_record() -> None:
    payload = _payload("0" * 40)
    source = payload["source_record"]
    assert isinstance(source, dict)
    source["tlc"] = {"check_deadlocks": False}

    with pytest.raises(ValidationError, match="requires an exact source record"):
        TaskSpec.model_validate(payload)


def test_deadlock_record_must_be_a_declared_document() -> None:
    payload = _payload("0" * 40)
    source = payload["source_record"]
    assert isinstance(source, dict)
    source["tlc"] = {
        "check_deadlocks": False,
        "record": {
            "path": "other/README.md",
            "line_start": 1,
            "line_end": 1,
        },
    }

    with pytest.raises(ValidationError, match="listed in source.documents"):
        TaskSpec.model_validate(payload)


def test_inventory_rejects_noncanonical_category_alias() -> None:
    payload = _payload("0" * 40)
    payload["category"] = "consensus_state_machine_replication"

    with pytest.raises(ValidationError, match="Input should be 'consensus_smr'"):
        TaskSpec.model_validate(payload)


def test_inventory_rejects_category_domain_mismatch() -> None:
    payload = _payload("0" * 40)
    payload["category"] = "memory_reclamation"

    with pytest.raises(
        ValidationError,
        match="category 'memory_reclamation' requires domain 'concurrent'",
    ):
        TaskSpec.model_validate(payload)


def test_import_requires_all_declared_files() -> None:
    payload = _payload("0" * 40, curator_status="source_validated")

    with pytest.raises(ValidationError, match="missing declared source files"):
        TaskSpec.model_validate(payload)


def test_dependency_closure_skips_standard_modules(tmp_path: Path) -> None:
    checkout, _ = _checkout(tmp_path)

    closure = dependency_closure(checkout, "spec/Protocol.tla")

    assert [path.name for path in closure] == [
        "Helper.tla",
        "Nested.tla",
        "Protocol.tla",
    ]


def _modules(tmp_path: Path, **modules: str) -> dict[str, Path]:
    paths = {}
    for relative, text in modules.items():
        name = relative.replace("__", "/") + ".tla"
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        paths[name] = path
    return paths


def test_config_entry_module_prefers_a_wrapper_above_the_root(
    tmp_path: Path,
) -> None:
    modules = _modules(
        tmp_path,
        spec__Protocol="---- MODULE Protocol ----\n====\n",
        spec__Test1="---- MODULE Test1 ----\nEXTENDS Protocol\n====\n",
    )

    assert config_entry_module(
        "spec/Protocol.tla", "spec/Test1.cfg", modules
    ) == "spec/Test1.tla"
    assert config_entry_module(
        "spec/Protocol.tla", "spec/model_liveness.cfg", modules
    ) == "spec/Protocol.tla"


def test_config_entry_module_keeps_a_declared_model_checking_root(
    tmp_path: Path,
) -> None:
    # `MC.tla` is the declared root and it extends `Protocol.tla`. A config
    # named after the module below the root belongs to the root, because the
    # root supplies the constant substitutions.
    modules = _modules(
        tmp_path,
        MC="---- MODULE MC ----\nEXTENDS Protocol\n====\n",
        Protocol="---- MODULE Protocol ----\n====\n",
    )

    assert config_entry_module("MC.tla", "Protocol.cfg", modules) == "MC.tla"


def test_stage1_input_digests_change_with_the_source_record(
    tmp_path: Path,
) -> None:
    package = tmp_path / "package"
    package.mkdir()
    (package / "task-input").mkdir()
    task = TaskSpec.model_validate(_payload("0" * 40))
    before = stage1_input_digests(task, package)

    (package / "task-input/interface.yaml").write_text(
        "schema_version: '1.0'\n", encoding="utf-8"
    )
    with_interface = stage1_input_digests(task, package)

    payload = _payload("0" * 40)
    source = payload["source_record"]
    assert isinstance(source, dict)
    source["tlc"] = {
        "check_deadlocks": False,
        "record": {
            "path": "spec/README.md",
            "line_start": 1,
            "line_end": 1,
        },
    }
    with_option = stage1_input_digests(TaskSpec.model_validate(payload), package)

    assert before["interface_sha256"] is None
    assert with_interface["interface_sha256"] is not None
    assert with_option["source_record_sha256"] != before["source_record_sha256"]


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


def test_dependency_scanner_ignores_raw_prose_before_module(tmp_path: Path) -> None:
    checkout, _ = _checkout(tmp_path)
    root = checkout / "spec" / "Protocol.tla"
    root.write_text(
        "An article says EXTENDS Ghost and INSTANCE Phantom.\n"
        "---- MODULE Protocol ----\n"
        "EXTENDS Naturals, Helper\n"
        "====\n",
        encoding="utf-8",
    )

    closure = dependency_closure(checkout, "spec/Protocol.tla")

    assert [path.name for path in closure] == ["Helper.tla", "Protocol.tla"]


def test_dependency_scanner_follows_multiline_extends(tmp_path: Path) -> None:
    checkout, _ = _checkout(tmp_path)
    root = checkout / "spec" / "Protocol.tla"
    root.write_text(
        "---- MODULE Protocol ----\n"
        "EXTENDS Naturals, Helper,\n"
        "        Nested\n"
        "====\n",
        encoding="utf-8",
    )

    closure = dependency_closure(checkout, "spec/Protocol.tla")

    assert [path.name for path in closure] == [
        "Helper.tla",
        "Nested.tla",
        "Protocol.tla",
    ]


def test_standard_modules_match_pinned_174_jar_inventory() -> None:
    assert STANDARD_MODULES == {
        "Bags",
        "FiniteSets",
        "Integers",
        "Naturals",
        "Randomization",
        "RealTime",
        "Reals",
        "Sequences",
        "TLC",
        "Toolbox",
    }
    assert {"Functions", "Json", "TLCExt"}.isdisjoint(STANDARD_MODULES)


def test_importer_copies_dependency_closure_verbatim(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"

    task, result = import_task_source(inventory, checkout=checkout, output=output)

    assert result["files_verified"] == 6
    assert task.curator_status == "source_validated"
    for item in task.local_files:
        assert (output / item.local_path).read_bytes() == (
            checkout / item.source_path
        ).read_bytes()
        assert item.sha256 == _sha((checkout / item.source_path).read_bytes())


def test_importer_includes_config_wrapper_dependency_closure(tmp_path: Path) -> None:
    checkout, _ = _checkout(tmp_path)
    (checkout / "spec" / "TestHelper.tla").write_text(
        "---- MODULE TestHelper ----\n====\n", encoding="utf-8"
    )
    (checkout / "spec" / "Test1.tla").write_text(
        "---- MODULE Test1 ----\nEXTENDS Protocol, TestHelper\n====\n",
        encoding="utf-8",
    )
    (checkout / "spec" / "Test1.cfg").write_text(
        "SPECIFICATION Spec\n", encoding="utf-8"
    )
    _git("add", ".", cwd=checkout)
    _git("commit", "-q", "--no-gpg-sign", "-m", "add wrapper", cwd=checkout)
    commit = _git("rev-parse", "HEAD", cwd=checkout)
    payload = _payload(commit)
    source = payload["source_record"]
    assert isinstance(source, dict)
    source["configs"] = ["spec/Test1.cfg"]
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(payload), encoding="utf-8")

    task, _ = import_task_source(
        inventory, checkout=checkout, output=tmp_path / "package"
    )

    imported = {item.source_path for item in task.local_files}
    assert {"spec/Test1.tla", "spec/TestHelper.tla"}.issubset(imported)


def test_importer_copies_pinned_external_modules_and_license(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    external, external_commit = _external_checkout(tmp_path)
    (checkout / "spec" / "Protocol.tla").write_text(
        "---- MODULE Protocol ----\n"
        "EXTENDS Naturals, Helper, CommunityHelper\n"
        "====\n",
        encoding="utf-8",
    )
    _git("add", ".", cwd=checkout)
    _git("commit", "-q", "--no-gpg-sign", "-m", "use external", cwd=checkout)
    commit = _git("rev-parse", "HEAD", cwd=checkout)
    payload = _with_external(_payload(commit), external_commit)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(payload), encoding="utf-8")
    output = tmp_path / "package"

    task, result = import_task_source(
        inventory,
        checkout=checkout,
        external_checkouts={"community-modules": external},
        output=output,
    )

    external_files = {
        (item.source_id, item.source_path): item for item in task.local_files
    }
    module = external_files[
        ("community-modules", "modules/CommunityHelper.tla")
    ]
    license_file = external_files[("community-modules", "LICENSE")]
    assert module.role.value == "external_dependency"
    assert license_file.role.value == "external_license"
    assert (output / module.local_path).read_bytes() == (
        external / "modules/CommunityHelper.tla"
    ).read_bytes()
    assert result["files_verified"] == 7


def test_importer_requires_declared_external_checkout(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    _, external_commit = _external_checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(
        yaml.safe_dump(_with_external(_payload(commit), external_commit)),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing external checkout"):
        import_task_source(
            inventory,
            checkout=checkout,
            output=tmp_path / "package",
        )


def test_importer_rejects_external_checkout_at_wrong_commit(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    external, external_commit = _external_checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(
        yaml.safe_dump(_with_external(_payload(commit), "f" * len(external_commit))),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="external checkout.*commit mismatch"):
        import_task_source(
            inventory,
            checkout=checkout,
            external_checkouts={"community-modules": external},
            output=tmp_path / "package",
        )


def test_importer_rejects_checkout_at_wrong_commit(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(
        yaml.safe_dump(_payload("f" * len(commit))),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="checkout commit mismatch"):
        import_task_source(
            inventory,
            checkout=checkout,
            output=tmp_path / "package",
        )


def test_validator_rejects_changed_imported_file(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"
    import_task_source(inventory, checkout=checkout, output=output)
    (output / "upstream/spec/Protocol.tla").write_text("changed", encoding="utf-8")

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        validate_intake_task(output / "hidden-eval-data/manifest.yaml")


def test_prompt_ready_requires_prompt_file(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"
    task, _ = import_task_source(inventory, checkout=checkout, output=output)
    updated = task.model_copy(update={"curator_status": "prompt_ready"})
    manifest = output / "hidden-eval-data/manifest.yaml"
    manifest.write_text(
        yaml.safe_dump(updated.model_dump(mode="json")),
        encoding="utf-8",
    )
    (output / "task-input").mkdir()

    with pytest.raises(ValueError, match="prompt does not exist"):
        validate_intake_task(manifest)


def _valid_prompt() -> str:
    sections = [
        "Model",
        "State",
        "Communication",
        "Transitions",
        "Faults",
        "Fairness",
        "Properties",
        "Observable Interface",
        "Deliverables",
    ]
    return "# Natural-language task\n\n" + "\n\n".join(
        f"## {section}\n\nBased on the source prose for {section}."
        for section in sections
    )


def test_prompt_ready_requires_structured_contract(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"
    task, _ = import_task_source(inventory, checkout=checkout, output=output)
    updated = task.model_copy(update={"curator_status": "prompt_ready"})
    manifest = output / "hidden-eval-data/manifest.yaml"
    manifest.write_text(
        yaml.safe_dump(updated.model_dump(mode="json")),
        encoding="utf-8",
    )
    (output / "task-input").mkdir()
    (output / "task-input/prompt.md").write_text(
        _valid_prompt().replace("## Fairness", "## Scheduling"),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Fairness"):
        validate_intake_task(manifest)


def test_prompt_ready_rejects_fenced_code(tmp_path: Path) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"
    task, _ = import_task_source(inventory, checkout=checkout, output=output)
    updated = task.model_copy(update={"curator_status": "prompt_ready"})
    manifest = output / "hidden-eval-data/manifest.yaml"
    manifest.write_text(
        yaml.safe_dump(updated.model_dump(mode="json")),
        encoding="utf-8",
    )
    (output / "task-input").mkdir()
    (output / "task-input/prompt.md").write_text(
        _valid_prompt() + "\n\n```tla\nInit == TRUE\n```\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="fenced code"):
        validate_intake_task(manifest)


@pytest.mark.parametrize(
    ("private_text", "message"),
    [
        ("\n\n## Source record\n\nPrivate source.", "source record"),
        ("\n\nSee https://example.com/spec.", "URL"),
        ("\n\nSee github.com/example/spec.", "repository name"),
        ("\n\nSource DOI: 10.0000/example.", "DOI"),
    ],
)
def test_prompt_ready_rejects_private_source_material(
    tmp_path: Path,
    private_text: str,
    message: str,
) -> None:
    checkout, commit = _checkout(tmp_path)
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    output = tmp_path / "package"
    task, _ = import_task_source(inventory, checkout=checkout, output=output)
    updated = task.model_copy(update={"curator_status": "prompt_ready"})
    manifest = output / "hidden-eval-data/manifest.yaml"
    manifest.write_text(
        yaml.safe_dump(updated.model_dump(mode="json")),
        encoding="utf-8",
    )
    (output / "task-input").mkdir()
    (output / "task-input/prompt.md").write_text(
        _valid_prompt() + private_text,
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=message):
        validate_intake_task(manifest)


def test_validate_task_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    payload = _payload("0" * 40)
    manifest = tmp_path / "hidden-eval-data/manifest.yaml"
    manifest.parent.mkdir()
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")
    (tmp_path / "README.md").write_text(
        """# Sample protocol

## Summary

This intake fixture records a sample protocol task.

## Why selected

This fixture tests package validation before source import.

## Criteria

**Required behavior.**

The scored prompt will define the task after intake.

**Behavior discriminators.**

The fixture does not define task-specific discriminators.

**Scope and assumptions.**

The fixture does not define a finite execution scope.

## Records
<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `unknown` | Source files are not imported. |
| `bounded_execution` | `unknown` | No bounded execution is recorded. |
| `bounded_behavior_comparison` | `unknown` | No behavior comparison is recorded. |
| `task_definition` | `unknown` | The task definition is not ready. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- All dataset properties are `unknown` during this intake fixture.
<!-- tlacurator:gaps:end -->

## Source record
The fixture uses a synthetic source declaration.

**References.**

- [Synthetic source](https://github.com/example/protocol)
""",
        encoding="utf-8",
    )

    exit_code = main(["validate-task", str(tmp_path)])

    assert exit_code == 0
    assert '"task_id": "sample-protocol"' in capsys.readouterr().out
