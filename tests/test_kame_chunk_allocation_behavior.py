from __future__ import annotations

import re
from pathlib import Path

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import (
    ObservableBehaviorContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/kame-chunk-allocation"
SOURCE = (
    PACKAGE
    / "upstream/kamepoolalloc/tests/tlaplus/ChunkAlloc_microscopic.tla"
)


def test_chunk_allocation_behavior_comparison_covers_complete_source_state() -> None:
    task, result = validate_intake_task(PACKAGE / "hidden-eval-data/manifest.yaml")
    contract = load_model(
        PACKAGE / "hidden-eval-data/source-adapter.yaml", ObservableBehaviorContract
    )

    assert task.task_id == "kame-chunk-allocation"
    assert result["prompt_verified"] is True
    assert contract.source_module == "ChunkAlloc_microscopic"
    assert contract.wrapper_module == "Solution"
    assert contract.constants == [
        "Threads",
        "OwnerThread",
        "NumWords",
        "BitsPerWord",
        "MaxOps",
        "Null",
    ]
    # A scored task hides its source names. The contract maps every source
    # variable to a public alias, so the map keys state the source state.
    assert sorted(contract.source_variables) == sorted(
        ["crossBatch", "flagsPacked", "localBit", "localExitWasReleaser", "localFlushWasReleaser", "localOldv", "mflags", "opsLeft", "owned", "pc", "reclaimed", "tlsFree"]
    )
    assert sorted(contract.variables) == sorted(contract.source_variables.values())
    assert contract.source_state_constraint is None
    assert contract.wrapper_state_constraint is None


def test_chunk_allocation_scope_is_minimal_cross_word_reclamation_scope() -> None:
    finite_config = (PACKAGE / "hidden-eval-data/behavior.cfg").read_text(encoding="utf-8")
    constants = extract_constant_config(finite_config)

    assert "Threads = {owner, freer}" in constants
    assert "OwnerThread = owner" in constants
    assert "NumWords = 2" in constants
    assert "BitsPerWord = 2" in constants
    assert "MaxOps = 2" in constants
    assert "Null = Null" in constants
    assert "SPECIFICATION" not in constants
    assert "INVARIANT" not in constants


def test_prompt_observable_api_is_declared_by_pinned_source() -> None:
    prompt = (PACKAGE / "task-input/prompt.md").read_text(encoding="utf-8")
    source_text = SOURCE.read_text(encoding="utf-8")

    observable = prompt.split("## Observable Interface", 1)[1].split(
        "## Deliverables", 1
    )[0]
    names = set(re.findall(r"`([A-Za-z][A-Za-z0-9_]*)", observable))
    expected = {
        "Threads",
        "OwnerThread",
        "NumWords",
        "BitsPerWord",
        "MaxOps",
        "Null",
        "mflags",
        "flagsPacked",
        "pc",
        "localOldv",
        "localBit",
        "localExitWasReleaser",
        "localFlushWasReleaser",
        "owned",
        "tlsFree",
        "crossBatch",
        "opsLeft",
        "reclaimed",
        "A_ReadFlags",
        "A_PickBit",
        "A_CAS",
        "A_BumpCount",
        "A_Done",
        "F_OwnerPush",
        "F_OwnerPushDone",
        "F_CrossEnqueue",
        "F_CrossEnqueueDone",
        "F_FlushBit",
        "F_FlushCheckRel",
        "O_OwnerRelease",
        "O_OwnerExit",
        "O_OwnerExitCheck",
        "X_Reclaim",
        "Words",
        "BitsInWord",
        "Slots",
        "WordOf",
        "SlotsInWord",
        "NumNonZeroWords",
        "PCs",
        "Init",
        "Next",
        "Spec",
        "Inv_NoDoubleClaim",
        "Inv_AtMostOneReclaim",
        "Inv_NoUseAfterReclaim",
        "Quiescent",
        "Inv_FlagsPackedConsistency",
        "Inv_BitmapAccountedFor",
    }

    # The prompt is anonymized, so it advertises public aliases. Map each one
    # back through the contract and check the pinned source declares the
    # source name. The property is unchanged: the prompt promises nothing that
    # the source does not define.
    contract = load_model(
        PACKAGE / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    to_source = {
        alias: source
        for mapping in (
            contract.source_variables,
            contract.source_actions,
            contract.source_operators,
        )
        for source, alias in mapping.items()
    }
    assert {to_source.get(name, name) for name in names} == expected
    for name in expected:
        assert re.search(
            rf"(?m)^\s*(?:{re.escape(name)}\b|.*\b{re.escape(name)}[,])",
            source_text,
        ), name


def test_prompt_owner_release_guard_matches_pinned_source() -> None:
    prompt = (PACKAGE / "task-input/prompt.md").read_text(encoding="utf-8")
    source_text = SOURCE.read_text(encoding="utf-8")
    owner_release = source_text.split("O_OwnerRelease(t) ==", 1)[1].split(
        "O_OwnerExit(t) ==", 1
    )[0]

    assert "slot pairs" not in prompt
    assert "idle, owner-marked" in prompt
    assert "/\\ flagsPacked.owned" in owner_release
    assert "flagsPacked.alive" not in owner_release


def test_gold_wrapper_is_a_module_header_rename_only() -> None:
    source_text = SOURCE.read_text(encoding="utf-8")
    old_header = (
        "------------------------- MODULE ChunkAlloc_microscopic "
        "-------------------------"
    )
    new_header = (
        "-------------------------------- MODULE Solution "
        "--------------------------------"
    )

    assert source_text.count(old_header) == 1
    source_candidate = source_text.replace(old_header, new_header, 1)
    assert source_candidate.count(new_header) == 1
    assert source_candidate.replace(new_header, old_header, 1) == source_text
    assert "A_CAS(t) ==" in source_text
    assert "F_FlushBit(u) ==" in source_text
    assert "X_Reclaim(t) ==" in source_text
