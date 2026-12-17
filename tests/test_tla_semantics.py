"""SANY resolves the TLA+ facts that text matching gets wrong."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from tla_toolkit.semantics import (
    SemanticsUnavailable,
    read_module,
)

BARRIER = Path(
    "dataset/tasks/abstract-thread-barrier/upstream/specifications/barriers"
)


def _read(name: str):
    try:
        return read_module(BARRIER / name)
    except SemanticsUnavailable as reason:
        pytest.skip(str(reason))


def test_an_unnamed_instance_re_homes_every_definition() -> None:
    """`APBarrier` supplies its actions through `INSTANCE Barrier`.

    Text matching finds no action in `APBarrier`, because the module states
    none. SANY reports the actions that the instance supplies, with the arity
    that each one takes.
    """

    semantics = _read("APBarrier.tla")

    assert semantics.root == "APBarrier"
    root = semantics.root_module()
    assert root.instances == ("Barrier",)
    assert {(item.name, item.arity) for item in root.own_definitions()} >= {
        ("b0", 1),
        ("b1", 0),
        ("Init", 0),
        ("Next", 0),
        ("Spec", 0),
    }


def test_two_modules_can_declare_one_substituted_variable() -> None:
    """`APBarrier` and `Barrier` both declare `pc`, and it is one variable.

    The instantiation edge makes the two declarations the same state variable.
    A reader that counts declarations alone calls this an ambiguity and refuses
    a specification that TLA+ accepts.
    """

    semantics = _read("APBarrier.tla")

    assert semantics.declares("pc") == ("APBarrier", "Barrier")
    assert semantics.root_module().variables == ("pc",)
    assert "Barrier" in semantics.modules["APBarrier"].instances


def test_the_next_state_relation_splits_into_named_leaf_actions() -> None:
    """`Next` decomposes to the actions that TLC reports coverage for.

    TLC expands a definition whose body is a disjunction and counts the leaves.
    A reader that stops at the first named operator reports the wrapper, which
    no coverage report ever counts.
    """

    semantics = _read("APBarrier.tla")

    step = next(
        item
        for item in semantics.root_module().definitions
        if item.name == "Next"
    )
    assert sorted(step.leaf_actions) == ["b0", "b1"]
    assert step.leaf_actions_complete is True


def test_the_reader_reports_a_missing_module_instead_of_guessing() -> None:
    with pytest.raises(ValueError):
        read_module(BARRIER / "NoSuchModule.tla")


def test_a_missing_java_is_not_a_source_defect(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A caller records a `ValueError` or an `OSError` as a source defect."""

    _read("APBarrier.tla")
    module = tmp_path / "Tiny.tla"
    module.write_text("---- MODULE Tiny ----\n====\n", encoding="utf-8")
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(SemanticsUnavailable, match="java not found"):
        read_module(module)


def test_concurrent_readers_isolate_standard_module_extraction() -> None:
    module = Path(
        "dataset/tasks/ewd840-ring-termination/upstream/specifications/ewd840/EWD840.tla"
    )
    search = (module.parent,)

    with ThreadPoolExecutor(max_workers=4) as pool:
        roots = list(
            pool.map(
                lambda _: read_module(module, search_paths=search).root,
                range(8),
            )
        )

    assert roots == ["EWD840"] * 8


def test_an_operator_parameter_keeps_its_arity(tmp_path: Path) -> None:
    """An interface must write `P(_)`, or SANY rejects the candidate probe."""

    module = tmp_path / "Higher.tla"
    module.write_text(
        "---- MODULE Higher ----\nApply(S, P(_)) == {P(x) : x \\in S}\n====\n",
        encoding="utf-8",
    )
    try:
        semantics = read_module(module)
    except SemanticsUnavailable as reason:
        pytest.skip(str(reason))

    (apply,) = [
        item for item in semantics.root_module().own_definitions()
        if item.name == "Apply"
    ]
    assert apply.parameters == ("S", "P(_)")
