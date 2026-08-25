from __future__ import annotations

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def load_manifest(task_id: str) -> dict[str, object]:
    path = ROOT / "dataset" / "tasks" / task_id / "hidden-eval-data/manifest.yaml"
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return payload


def test_raft_add_remove_does_not_supply_missing_max_cluster_size() -> None:
    package = ROOT / "dataset/tasks/raft-reconfiguration-add-remove"
    manifest = load_manifest("raft-reconfiguration-add-remove")
    config = (
        package
        / "upstream/specifications/standard-raft/RaftWithReconfigAddRemove.cfg"
    ).read_text(encoding="utf-8")
    source = (
        package
        / "upstream/specifications/standard-raft/RaftWithReconfigAddRemove.tla"
    ).read_text(encoding="utf-8")

    assert "MinClusterSize = 2" in config
    assert "MaxClusterSize =" not in config
    assert "MinClusterSize, MaxClusterSize" in source
    local_files = manifest["local_files"]
    assert isinstance(local_files, list)
    assert not any(
        isinstance(item, dict)
        and str(item.get("source_path", "")).endswith(".tla")
        and item.get("source_path") != manifest["source_record"]["root"]
        for item in local_files
    )


def test_dfinity_ledger_does_not_supply_missing_default_memo() -> None:
    package = ROOT / "dataset/tasks/dfinity-ledger-archive"
    manifest = load_manifest("dfinity-ledger-archive")
    config = (package / "upstream/tla/ledger-archive/Ledger.cfg").read_text(
        encoding="utf-8"
    )

    assert config.splitlines() == [
        "SPECIFICATION Spec",
        r"\* Add statements after this line.",
    ]
    assert "DEFAULT_MEMO" not in config
    local_files = manifest["local_files"]
    assert isinstance(local_files, list)
    assert all(
        not (
            isinstance(item, dict)
            and str(item.get("source_path", "")).endswith("Ledger_TLC.tla")
        )
        for item in local_files
    )
