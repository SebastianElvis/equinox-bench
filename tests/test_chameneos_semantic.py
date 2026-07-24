from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.task_semantic import (
    ObservableSemanticContract,
    extract_constant_config,
    render_refinement_wrapper,
    render_semantic_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/chameneos-concurrency-game"
ORACLE = PACKAGE / "upstream/specifications/Chameneos/Chameneos.tla"
IMPORTED_CONFIG = PACKAGE / "upstream/specifications/Chameneos/Chameneos.cfg"


def _contract() -> ObservableSemanticContract:
    return load_model(
        PACKAGE / "analysis/semantic-validation/contract.yaml", ObservableSemanticContract
    )


def test_chameneos_contract_covers_complete_declared_state() -> None:
    task, result = validate_intake_task(PACKAGE / "task.yaml")
    contract = _contract()

    assert task.task_id == "chameneos-concurrency-game"
    assert result["prompt_verified"] is True
    assert contract.oracle_module == "Chameneos"
    assert contract.candidate_module == "Solution"
    assert contract.constants == ["M", "N"]
    assert contract.variables == [
        "chameneoses",
        "meetingPlace",
        "numMeetings",
    ]
    assert contract.nullary_operator_overrides == {
        "Faded": "Faded",
        "MeetingPlaceEmpty": "MeetingPlaceEmpty",
    }


def test_chameneos_scope_is_exact_imported_constants_extraction() -> None:
    imported = IMPORTED_CONFIG.read_text(encoding="utf-8")
    permanent = (PACKAGE / "analysis/semantic-validation/config.cfg").read_text(encoding="utf-8")

    assert extract_constant_config(imported) == permanent.rstrip("\n")
    assert "N = 4" in permanent
    assert "M = 4" in permanent
    assert "Faded = Faded" in permanent
    assert "MeetingPlaceEmpty = MeetingPlaceEmpty" in permanent
    assert "INVARIANT" not in permanent
    assert "SPECIFICATION" not in permanent


def test_chameneos_gold_candidate_is_header_rename_only() -> None:
    source = ORACLE.read_bytes()
    old = b"MODULE Chameneos"
    new = b"MODULE Solution"

    assert source.count(old) == 1
    candidate = source.replace(old, new, 1)
    assert candidate.replace(new, old, 1) == source
    assert hashlib.sha256(source).hexdigest() == (
        "0e709f85c9fd764e8410fd57201b5c0900eb5bcb881168709c2376e921b29b32"
    )
    assert hashlib.sha256(candidate).hexdigest() == (
        "f814c969d5adc97cb6392eb744cbe120b5af41c968e7641ddce4344056b8a0e9"
    )


def test_chameneos_wrapper_uses_module_qualified_operator_overrides() -> None:
    contract = _contract()
    wrapper = render_refinement_wrapper(
        module_name="SemanticOracleToCandidate",
        source_module="Chameneos",
        target_module="Solution",
        contract=contract,
    )
    config = render_semantic_config(
        (PACKAGE / "analysis/semantic-validation/config.cfg").read_text(encoding="utf-8"),
        nullary_operator_overrides=contract.nullary_operator_overrides,
        declared_constants=contract.constants,
        instantiated_modules=("Chameneos", "Solution"),
    )

    assert (
        "CONSTANTS M, N, SemanticOverride_Faded, "
        "SemanticOverride_MeetingPlaceEmpty"
    ) in wrapper
    assert "Faded <- Faded" not in wrapper
    assert "MeetingPlaceEmpty <- MeetingPlaceEmpty" not in wrapper
    for module in ("Chameneos", "Solution"):
        assert (
            f"Faded <- [{module}] SemanticOverride_Faded"
            in config
        )
        assert (
            f"MeetingPlaceEmpty <- [{module}] "
            "SemanticOverride_MeetingPlaceEmpty"
        ) in config
    assert "SemanticOverride_Faded = Faded" in config
    assert (
        "SemanticOverride_MeetingPlaceEmpty = MeetingPlaceEmpty"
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
        render_semantic_config(
            (PACKAGE / "analysis/semantic-validation/config.cfg").read_text(encoding="utf-8"),
            declared_constants=["M", "N"],
        )

