from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

from tla_agent_bench.breadth_semantic import ObservableSemanticContract

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
SURFACE_SCRIPT = ROOT / "scripts/build_contract_scaffolding_audit.py"
DISK_TASK = ROOT / "breadth-tasks/disk-paxos-hdisk-synod"


def _probe_module():
    spec = importlib.util.spec_from_file_location("standard_export_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _surface_module():
    spec = importlib.util.spec_from_file_location("surface_audit", SURFACE_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_outer_module_parsers_ignore_only_an_archival_suffix() -> None:
    module = _probe_module()
    source = """---- MODULE Current ----
EXTENDS Naturals
CONSTANT Item
VARIABLE state
Init == state = Item
Next == UNCHANGED state
====
\\* Historical text after the actual module.
OldSpec == TRUE
====
"""

    assert set(module._root_operator_definitions(source)) == {"Init", "Next"}
    assert set(module._root_constant_declarations(source)) == {"Item"}
    assert set(module._root_variable_declarations(source)) == {"state"}
    assert module._direct_extended_modules(source) == ["Naturals"]


def test_pluscal_numeric_leading_variable_is_kept_exact() -> None:
    source = b"""---- MODULE Generated ----
VARIABLES maxBal, 2avSent
Init == /\\ maxBal = 0 /\\ 2avSent = {}
====
"""

    surface = _surface_module().parse_top_level_surface(source)

    assert surface["supported"] is True
    assert surface["variables"] == ["2avSent", "maxBal"]
    contract = ObservableSemanticContract(
        oracle_module="Generated",
        variables=["2avSent", "maxBal"],
    )
    assert contract.variables == ["2avSent", "maxBal"]


def test_disk_paxos_cardinality_resolves_through_finitesets_edge() -> None:
    module = _probe_module()
    manifest = module.load_yaml(DISK_TASK / "breadth-task.yaml")
    source = DISK_TASK / "upstream/specifications/diskpaxos/MC_HDiskSynod.tla"
    config = DISK_TASK / "upstream/specifications/diskpaxos/MC_HDiskSynod.cfg"
    probe = {
        "task_id": manifest["task_id"],
        "package_path": DISK_TASK.relative_to(ROOT).as_posix(),
        "manifest_path": (DISK_TASK / "breadth-task.yaml")
        .relative_to(ROOT)
        .as_posix(),
        "source_path": source.relative_to(ROOT).as_posix(),
        "source_sha256": _sha256(source),
        "config_local_path": config.relative_to(DISK_TASK).as_posix(),
        "config_upstream_path": "specifications/diskpaxos/MC_HDiskSynod.cfg",
        "config_sha256": _sha256(config),
        "module_name": "MC_HDiskSynod",
        "variables": [
            "allInput",
            "chosen",
            "disk",
            "dblock",
            "phase",
            "disksWritten",
            "blocksRead",
            "input",
            "output",
        ],
        "constants": ["BallotCountPerProcess"],
    }

    bindings, _ = module.infer_audited_config_bindings(probe)

    assert bindings["config_scope_extends"] == ["FiniteSets"]
    assert bindings["config_scope_operators"]["IsMajorityImpl"] == (
        "Cardinality(s) * 2 > N"
    )
