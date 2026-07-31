from __future__ import annotations

import importlib.machinery
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _module():
    """Load the generator, which ships as a script without a .py suffix."""

    spec = importlib.util.spec_from_loader(
        "derive_interface",
        importlib.machinery.SourceFileLoader(
            "derive_interface", str(ROOT / "scripts/derive-interface")
        ),
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


derive = _module()


def test_signature_uses_the_parameter_names_the_source_wrote() -> None:
    assert derive._signature("ProcSet", ()) == "ProcSet"
    assert derive._signature("LeftFork", ("p",)) == "LeftFork(p)"
    assert derive._signature("ShareFork", ("p", "q")) == "ShareFork(p, q)"


def test_an_instance_qualified_name_is_not_declarable() -> None:
    # SANY reports a definition that an INSTANCE supplies under a qualified
    # name. No candidate module can define that name, so the interface drops
    # it rather than requiring something impossible.
    assert derive._is_declarable("IsLocalClockWithinDrift")
    assert not derive._is_declarable("API!IsLocalClockWithinDrift")


def test_the_transition_system_operators_are_not_actions() -> None:
    for name in ("Next", "Spec", "Init", "TypeOK"):
        assert name in derive._NOT_AN_ACTION


def test_the_pluscal_variable_tuple_is_not_an_operator() -> None:
    assert "vars" in derive._NOT_AN_OPERATOR


@pytest.mark.parametrize(
    "task_id",
    ["dining-philosophers", "abstract-thread-barrier", "bounded-blocking-queue"],
)
def test_a_derived_record_names_the_actions_that_tlc_reports(task_id: str) -> None:
    # The bounded-execution record holds the action counts that TLC reported.
    # Every name the interface requires must appear there, or a reachability
    # check can never observe it.
    import yaml

    package = ROOT / "dataset/tasks" / task_id
    record, _ = derive.derive_interface(package)
    actions = {
        name.split("(", 1)[0] for name in record["interface"]["actions"]
    }
    assert actions, "the record must name at least one action"
    declared = actions.union(
        name.split("(", 1)[0] for name in record["interface"]["operators"]
    )

    report = yaml.safe_load(
        (package / "analysis/bounded-execution.yaml").read_text(encoding="utf-8")
    )
    reported: set[str] = set()
    for run in report.get("tlc") or []:
        reported.update((run.get("action_counts") or {}).keys())
    if not reported:
        pytest.skip("the stored record holds no coverage counts")
    # TLC names an action that an INSTANCE supplies anonymously, so a derived
    # name may be absent from a coverage report. The opposite may not happen:
    # a name that TLC reports must appear in the interface, or the record
    # hides a transition that the source takes.
    assert reported <= declared, (
        f"{task_id}: TLC reports names the interface omits: "
        f"{sorted(reported - declared)}"
    )


def test_a_derived_record_validates_against_the_public_schema() -> None:
    from tla_agent_bench.models import InterfaceRecord

    record, _ = derive.derive_interface(ROOT / "dataset/tasks/dining-philosophers")
    parsed = InterfaceRecord.model_validate(record)
    assert parsed.task_id == "dining-philosophers"
    assert parsed.interface.actions
