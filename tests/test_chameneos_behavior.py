from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    extract_constant_config,
    render_refinement_wrapper,
    render_behavior_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/chameneos-concurrency-game"
SOURCE = PACKAGE / "upstream/specifications/Chameneos/Chameneos.tla"
IMPORTED_CONFIG = PACKAGE / "upstream/specifications/Chameneos/Chameneos.cfg"


def _contract() -> ObservableBehaviorContract:
    return load_model(
        PACKAGE / "analysis/behavior-validation/contract.yaml", ObservableBehaviorContract
    )


def test_chameneos_contract_covers_complete_declared_state() -> None:
    task, result = validate_intake_task(PACKAGE / "task.yaml")
    contract = _contract()

    assert task.task_id == "chameneos-concurrency-game"
    assert result["prompt_verified"] is True
    assert contract.source_module == "Chameneos"
    assert contract.wrapper_module == "Solution"
    assert contract.constants == ["M", "N"]
    # A scored task hides its source names. The contract maps every source
    # variable to a public alias, so the map keys state the source state.
    assert sorted(contract.source_variables) == sorted(
        ["chameneoses", "meetingPlace", "numMeetings"]
    )
    assert sorted(contract.variables) == sorted(contract.source_variables.values())
    assert contract.nullary_operator_overrides == {
        "Faded": "Faded",
        "MeetingPlaceEmpty": "MeetingPlaceEmpty",
    }


def test_chameneos_scope_is_exact_imported_constants_extraction() -> None:
    imported = IMPORTED_CONFIG.read_text(encoding="utf-8")
    permanent = (PACKAGE / "analysis/behavior-validation/config.cfg").read_text(encoding="utf-8")

    assert extract_constant_config(imported) == permanent.rstrip("\n")
    assert "N = 4" in permanent
    assert "M = 4" in permanent
    assert "Faded = Faded" in permanent
    assert "MeetingPlaceEmpty = MeetingPlaceEmpty" in permanent
    assert "INVARIANT" not in permanent
    assert "SPECIFICATION" not in permanent


def test_chameneos_gold_wrapper_is_header_rename_only() -> None:
    source = SOURCE.read_bytes()
    old = b"MODULE Chameneos"
    new = b"MODULE Solution"

    assert source.count(old) == 1
    wrapper = source.replace(old, new, 1)
    assert wrapper.replace(new, old, 1) == source
    assert hashlib.sha256(source).hexdigest() == (
        "0e709f85c9fd764e8410fd57201b5c0900eb5bcb881168709c2376e921b29b32"
    )
    assert hashlib.sha256(wrapper).hexdigest() == (
        "f814c969d5adc97cb6392eb744cbe120b5af41c968e7641ddce4344056b8a0e9"
    )


def test_chameneos_wrapper_uses_module_qualified_operator_overrides() -> None:
    contract = _contract()
    wrapper = render_refinement_wrapper(
        module_name="BehaviorUpstreamToWrapper",
        source_module="Chameneos",
        target_module="Solution",
        contract=contract,
    )
    config = render_behavior_config(
        (PACKAGE / "analysis/behavior-validation/config.cfg").read_text(encoding="utf-8"),
        nullary_operator_overrides=contract.nullary_operator_overrides,
        declared_constants=contract.constants,
        instantiated_modules=("Chameneos", "Solution"),
    )

    assert (
        "CONSTANTS M, N, BehaviorOverride_Faded, "
        "BehaviorOverride_MeetingPlaceEmpty"
    ) in wrapper
    assert "Faded <- Faded" not in wrapper
    assert "MeetingPlaceEmpty <- MeetingPlaceEmpty" not in wrapper
    for module in ("Chameneos", "Solution"):
        assert (
            f"Faded <- [{module}] BehaviorOverride_Faded"
            in config
        )
        assert (
            f"MeetingPlaceEmpty <- [{module}] "
            "BehaviorOverride_MeetingPlaceEmpty"
        ) in config
    assert "BehaviorOverride_Faded = Faded" in config
    assert (
        "BehaviorOverride_MeetingPlaceEmpty = MeetingPlaceEmpty"
        in config
    )


def test_chameneos_scope_fails_if_overrides_are_not_declared() -> None:
    with pytest.raises(
        ValueError,
        match=(
            "undeclared root-level finite operator override: "
            "Faded, MeetingPlaceEmpty"
        ),
    ):
        render_behavior_config(
            (PACKAGE / "analysis/behavior-validation/config.cfg").read_text(encoding="utf-8"),
            declared_constants=["M", "N"],
        )

