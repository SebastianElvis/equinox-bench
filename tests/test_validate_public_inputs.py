from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tla_dataset_curator import cli, validate_public_inputs


def test_release_gate_accepts_sync_check_option(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(validate_public_inputs, "TASKS", tmp_path)
    metadata = tmp_path / "metadata.yaml"
    metadata.write_text("tasks: []\n", encoding="utf-8")
    monkeypatch.setattr(validate_public_inputs, "METADATA", metadata)

    assert validate_public_inputs.main(["--check"]) == 0


def test_release_gate_rejects_a_missing_selected_task(tmp_path: Path) -> None:
    failures = validate_public_inputs.validate_all(
        tasks_root=tmp_path,
        task_ids={"missing-task"},
    )

    assert failures == [("missing-task", "selected task directory is missing")]


def test_release_gate_selects_only_satisfied_task_definitions(
    tmp_path: Path,
) -> None:
    metadata = tmp_path / "metadata.yaml"
    metadata.write_text(
        yaml.safe_dump(
            {
                "tasks": [
                    {
                        "task_id": "accepted",
                        "properties": {
                            "bounded_execution": {"state": "satisfied"},
                            "task_definition": {"state": "satisfied"},
                        },
                    },
                    {
                        "task_id": "prompt-defect",
                        "properties": {
                            "bounded_execution": {"state": "satisfied"},
                            "task_definition": {"state": "not_satisfied"},
                        },
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    assert validate_public_inputs.evaluation_task_ids(metadata) == {"accepted"}


def test_release_gate_redacts_a_source_scan_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    task = tmp_path / "task-a"
    task.mkdir()
    monkeypatch.setattr(
        validate_public_inputs,
        "source_declaration_names",
        lambda task_root: (_ for _ in ()).throw(
            ValueError("HiddenModule at /Users/private/repository")
        ),
    )

    failures = validate_public_inputs.validate_all(
        tasks_root=tmp_path,
        task_ids={"task-a"},
    )

    assert failures == [("task-a", "source declaration scan failed")]
    assert "HiddenModule" not in str(failures)
    assert "/Users/" not in str(failures)


def test_release_gate_keeps_selected_task_when_manifest_status_is_unknown(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        validate_public_inputs,
        "source_declaration_names",
        lambda task_root: frozenset(),
    )
    task = tmp_path / "task-a"
    (task / "task-input").mkdir(parents=True)
    (task / "hidden-eval-data").mkdir()
    (task / "hidden-eval-data/manifest.yaml").write_text(
        """prompt_version: '1.0'
dataset_properties:
  bounded_execution: unknown
  task_definition: satisfied
""",
        encoding="utf-8",
    )
    (task / "hidden-eval-data/source-adapter.yaml").write_text(
        "init_operator: Init\nnext_operator: Next\n",
        encoding="utf-8",
    )
    (task / "task-input/interface.yaml").write_text(
        """interface:
  constants: []
  variables: []
  actions: []
  operators: [Init, Next, O1]
""",
        encoding="utf-8",
    )
    (task / "task-input/prompt.md").write_text(
        """## Observable Interface

- Constants: none
- Variables: none
- Actions: none
- Operators: `Init`, `Next`

## Deliverables
""",
        encoding="utf-8",
    )
    metadata = tmp_path / "metadata.yaml"
    metadata.write_text(
        yaml.safe_dump(
            {
                "tasks": [
                    {
                        "task_id": "task-a",
                        "properties": {
                            "bounded_execution": {"state": "satisfied"},
                            "task_definition": {"state": "satisfied"},
                        },
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    failures = validate_public_inputs.validate_all(
        tasks_root=tmp_path, metadata_path=metadata
    )

    assert failures == [
        (
            "task-a",
            "invalid public interface: the observable section has 1 missing and 0 extra item(s)",
        )
    ]

    failures_after_second_sync = validate_public_inputs.validate_all(
        tasks_root=tmp_path, metadata_path=metadata
    )
    assert failures_after_second_sync == failures


def test_sync_check_validates_the_old_and_new_task_sets(monkeypatch) -> None:
    generator_calls: list[list[str]] = []
    gate_calls: list[set[str]] = []
    selections = iter(({"old-task"}, {"new-task"}))

    def run_generator(arguments: list[str]) -> int:
        generator_calls.append(arguments)
        return 0

    def run_gate(task_ids: set[str]) -> int:
        gate_calls.append(set(task_ids))
        return 0

    monkeypatch.setattr(cli, "evaluation_task_ids", lambda: next(selections))
    monkeypatch.setattr(cli, "validate_selected", run_gate)
    for name in (
        "sync_interfaces",
        "sync_properties",
        "sync_rationales",
        "build_metadata",
    ):
        monkeypatch.setattr(cli, name, run_generator)

    assert cli._sync_all(check=True) == 0
    assert generator_calls == [["--check"]] * 4
    assert gate_calls == [
        {"old-task"},
        {"old-task", "new-task"},
    ]


def test_sync_stops_before_generators_when_release_gate_fails(monkeypatch) -> None:
    generator_calls: list[list[str]] = []
    monkeypatch.setattr(cli, "evaluation_task_ids", lambda: {"old-task"})
    monkeypatch.setattr(cli, "validate_selected", lambda task_ids: 1)

    def generator(arguments: list[str]) -> int:
        generator_calls.append(arguments)
        return 0

    for name in (
        "sync_interfaces",
        "sync_properties",
        "sync_rationales",
        "build_metadata",
    ):
        monkeypatch.setattr(cli, name, generator)

    assert cli._sync_all(check=True) == 1
    assert generator_calls == []


def test_sync_fails_when_the_generated_interface_breaks_the_gate(monkeypatch) -> None:
    generator_calls: list[list[str]] = []
    gate_results = iter((0, 1))

    monkeypatch.setattr(cli, "evaluation_task_ids", lambda: {"task-a"})
    monkeypatch.setattr(
        cli,
        "validate_selected",
        lambda task_ids: next(gate_results),
    )

    def run_generator(arguments: list[str]) -> int:
        generator_calls.append(arguments)
        return 0

    for name in (
        "sync_interfaces",
        "sync_properties",
        "sync_rationales",
        "build_metadata",
    ):
        monkeypatch.setattr(cli, name, run_generator)

    assert cli._sync_all(check=False) == 1
    assert generator_calls == [[]] * 4
