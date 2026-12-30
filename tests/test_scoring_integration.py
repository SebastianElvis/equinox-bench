"""The five-check evaluator, applied against the source module.

The check tests use one task whose source module is small, so the whole
bidirectional comparison finishes in a few seconds. The unit tests below need
no TLC at all.
"""

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

import pytest

from tla_agent_bench.evaluator.sandbox import redact_result
from tla_agent_bench.evaluator.schema import Check, CheckResult
from tla_agent_bench.evaluator.scoring import (
    _candidate_contract_errors,
    _candidate_interface_module,
    _copy_tree_without_overwrite,
    _behavior_check,
    execution_configuration,
    score_task,
    behavior_reference,
)
from tla_agent_bench.interface import declared_interface
from tla_agent_bench.models import DeclaredInterface
from tla_toolkit.toolchain import TlaToolchain
from tla_toolkit.semantics import Module
from tla_agent_bench.tla.behavior import (
    load_behavior_contract,
    ObservableBehaviorContract,
    rewrite_source_as_candidate,
)
from tla_agent_bench.io import load_model
from tla_agent_bench.evaluator.validation import (
    ValidationFailure,
    validate_task_package,
)

ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "dataset/tasks/aiorwlock-current-production"
FAITHFUL = ROOT / "tests/fixtures/submissions/aiorwlock-current-production"


def _toolchain() -> TlaToolchain:
    configured = os.environ.get("TLAPLUS_JAR")
    jar = Path(configured) if configured else ROOT / "tools/tla2tools.jar"
    if not jar.is_file():
        pytest.skip("run scripts/fetch-tools to enable TLC integration tests")
    return TlaToolchain(jar)


def _candidate(tmp_path: Path, name: str, *replacements: tuple[str, str]) -> Path:
    """Copy the faithful candidate and apply exact text replacements."""

    submission = tmp_path / name
    shutil.copytree(FAITHFUL, submission)
    module = submission / "Solution.tla"
    source = module.read_text(encoding="utf-8")
    for old, new in replacements:
        assert old in source, old
        source = source.replace(old, new, 1)
    module.write_text(source, encoding="utf-8")
    return submission


def _verdicts(result) -> dict[str, str]:
    return {check.check.value: check.verdict for check in result.checks}


# --- Package and reference records -----------------------------------------


def test_candidate_interface_sany_rejects_comment_only_required_name(
    tmp_path: Path,
) -> None:
    interface = declared_interface(ROOT / "dataset/tasks/chang-roberts-election")
    source = (
        ROOT / "tests/fixtures/submissions/chang-roberts-election/Solution.tla"
    ).read_text(encoding="utf-8")
    (tmp_path / "Solution.tla").write_text(
        source.replace("Safety == WinnerCorrect", r"\* Safety == WinnerCorrect"),
        encoding="utf-8",
    )
    (tmp_path / "CandidateInterface.tla").write_text(
        _candidate_interface_module(interface),
        encoding="utf-8",
    )
    result = _toolchain().sany("CandidateInterface.tla", tmp_path)
    assert result.exit_code == 0
    assert "Semantic errors:" in result.stdout + result.stderr


def test_observable_defined_as_an_operator_fails_the_package(
    tmp_path: Path,
) -> None:
    """An observable must be a state variable; a definition passes SANY only.

    Before G1 checked this, the comparison raised a Python error for the
    missing variable, and the run recorded an evaluator error.
    """

    submission = _candidate(
        tmp_path,
        "operator-observable",
        ("VARIABLES V1,\n          V2,\n          V3", "VARIABLES V1,\n          W2,\n          V3\nV2 == W2"),
        ("_<<V1, V2, V3>>", "_<<V1, W2, V3>>"),
    )
    result = score_task(TASK, submission, _toolchain())

    package = result.checks[0]
    assert result.infrastructure_error is None
    assert package.verdict == "fail"
    assert package.diagnostics["contract_errors"] == [
        "observable variables not declared as variables: V2"
    ]


def test_candidate_interface_sany_rejects_wrong_action_arity(
    tmp_path: Path,
) -> None:
    interface = declared_interface(ROOT / "dataset/tasks/chang-roberts-election")
    source = (
        ROOT / "tests/fixtures/submissions/chang-roberts-election/Solution.tla"
    ).read_text(encoding="utf-8")
    source = source.replace("Start(n) ==", "Start(n, q) ==")
    (tmp_path / "Solution.tla").write_text(source, encoding="utf-8")
    (tmp_path / "CandidateInterface.tla").write_text(
        _candidate_interface_module(interface),
        encoding="utf-8",
    )
    assert "Semantic errors:" in (
        _toolchain().sany("CandidateInterface.tla", tmp_path).stdout
    )


def test_candidate_interface_sany_rejects_wrong_constant_arity(
    tmp_path: Path,
) -> None:
    (tmp_path / "Solution.tla").write_text(
        "---- MODULE Solution ----\n"
        "CONSTANT Lookup(_)\n"
        "====\n",
        encoding="utf-8",
    )
    (tmp_path / "CandidateInterface.tla").write_text(
        _candidate_interface_module(
            DeclaredInterface(constants=["Lookup"]),
            {"Lookup": 3},
        ),
        encoding="utf-8",
    )

    output = _toolchain().sany("CandidateInterface.tla", tmp_path)

    assert "Semantic errors:" in output.stdout + output.stderr


def test_candidate_interface_uses_reserved_probe_parameters(
    tmp_path: Path,
) -> None:
    """An imported variable cannot also name an interface probe parameter."""

    (tmp_path / "Solution.tla").write_text(
        "---- MODULE Solution ----\n"
        "VARIABLE val\n"
        "O9(argument) == argument\n"
        "====\n",
        encoding="utf-8",
    )
    probe = _candidate_interface_module(
        DeclaredInterface(variables=["val"], operators=["O9(val)"])
    )
    (tmp_path / "CandidateInterface.tla").write_text(probe, encoding="utf-8")

    output = _toolchain().sany("CandidateInterface.tla", tmp_path)

    assert output.exit_code == 0
    assert "Semantic errors:" not in output.stdout + output.stderr
    assert "TlaAgentBenchReservedOperator_O9(" in probe
    assert "O9(TlaAgentBenchReservedParameter1)" in probe


def test_candidate_contract_rejects_extra_and_wrong_kind_constants() -> None:
    interface = DeclaredInterface(
        constants=["Node"],
        operators=["Init", "Next"],
    )
    module = Module(
        name="Solution",
        constants=("Node", "Init", "HelperScope"),
    )

    errors = _candidate_contract_errors(interface, module)

    assert errors == [
        "extra candidate constants: HelperScope, Init",
        "required operators declared as constants: Init",
    ]


def test_candidate_interface_passes_an_operator_argument(
    tmp_path: Path,
) -> None:
    (tmp_path / "Solution.tla").write_text(
        "---- MODULE Solution ----\n"
        "O2(S, P(_)) == CHOOSE x \\in S : P(x)\n"
        "====\n",
        encoding="utf-8",
    )
    probe = _candidate_interface_module(DeclaredInterface(operators=["O2(S, P(_))"]))
    (tmp_path / "CandidateInterface.tla").write_text(probe, encoding="utf-8")

    output = _toolchain().sany("CandidateInterface.tla", tmp_path)

    assert "Semantic errors:" not in output.stdout + output.stderr


def test_candidate_contract_accepts_a_constant_that_the_configuration_binds() -> None:
    errors = _candidate_contract_errors(
        DeclaredInterface(constants=["Proc"]),
        Module(name="Solution", constants=("Proc", "None", "Helper")),
        required_constants=["Proc"],
        bound_constants=["None"],
    )

    assert errors == ["extra candidate constants: Helper"]


def test_candidate_contract_rejects_a_missing_required_constant() -> None:
    errors = _candidate_contract_errors(
        DeclaredInterface(constants=["Node"]),
        Module(name="Solution"),
    )

    assert errors == ["missing required constants: Node"]


def test_task_public_copy_allows_only_identical_submission_copy(
    tmp_path: Path,
) -> None:
    public = tmp_path / "public"
    destination = tmp_path / "submission"
    public.mkdir()
    destination.mkdir()
    (public / "Library.tla").write_text("---- MODULE Library ----\n====\n")
    (destination / "Library.tla").write_text("---- MODULE Library ----\n====\n")

    _copy_tree_without_overwrite(public, destination, allow_identical=True)

    (destination / "Library.tla").write_text(
        "---- MODULE Library ----\nChanged == TRUE\n====\n"
    )
    with pytest.raises(ValidationFailure, match="collides"):
        _copy_tree_without_overwrite(public, destination, allow_identical=True)


def test_missing_scoring_reference_is_an_error(tmp_path: Path) -> None:
    """A package without the scoring reference must report an explicit error."""

    assert behavior_reference(TASK) == (
        (TASK / "hidden-eval-data/source-adapter.yaml").resolve(),
        (TASK / "hidden-eval-data/behavior.cfg").resolve(),
    )
    task_root = tmp_path / "task"
    shutil.copytree(TASK, task_root)
    (task_root / "hidden-eval-data/source-adapter.yaml").unlink()
    with pytest.raises(ValidationFailure, match="scoring reference"):
        behavior_reference(task_root)
    with pytest.raises(ValidationFailure, match="scoring reference"):
        score_task(task_root, FAITHFUL, _toolchain())


def test_execution_configuration_requires_a_small_bound() -> None:
    task = validate_task_package(TASK)
    assert execution_configuration(task).kind == "small"
    without_small = task.model_copy(update={"configurations": []})
    with pytest.raises(ValidationFailure, match="small configuration"):
        execution_configuration(without_small)


# --- The five checks ---------------------------------------------------------


def test_faithful_candidate_passes_every_check() -> None:
    result = score_task(TASK, FAITHFUL, _toolchain())

    assert [check.check for check in result.checks] == list(Check)
    assert _verdicts(result) == {check.value: "pass" for check in Check}
    assert result.passed
    assert result.infrastructure_error is None
    assert result.metrics["tlc_distinct_states"] > 1


def test_restrictive_candidate_fails_required_behavior(tmp_path: Path) -> None:
    """A candidate that omits a source transition lacks required behavior."""

    submission = _candidate(
        tmp_path,
        "restrictive",
        (
            "         \\/ /\\ WOwn(t)\n"
            "            /\\ V3' = [V3 EXCEPT ![t] = \"WriteRead\"]\n"
            "            /\\ V1' = V1 + 1\n"
            "            /\\ UNCHANGED V2\n",
            "",
        ),
    )
    result = score_task(TASK, submission, _toolchain())

    assert not result.passed
    assert result.infrastructure_error is None
    assert _verdicts(result)["required_behavior"] == "fail"
    assert _verdicts(result)["extra_behavior"] == "pass"


def test_permissive_candidate_fails_extra_behavior(tmp_path: Path) -> None:
    """A candidate that drops a guard permits behavior the source module forbids."""

    submission = _candidate(
        tmp_path,
        "permissive",
        (
            "         /\\ UNCHANGED V1\n"
            "         /\\ V3[t] \\in {\"Waiting\"}\n",
            "         /\\ UNCHANGED V1\n",
        ),
    )
    result = score_task(TASK, submission, _toolchain())

    assert not result.passed
    assert result.infrastructure_error is None
    assert _verdicts(result)["extra_behavior"] == "fail"
    assert _verdicts(result)["required_behavior"] == "pass"


# --- A fault that the candidate causes inside the behavior comparison -------
#
# An infrastructure error removes the attempt from the denominator. A fault
# that the candidate causes must therefore fail the behavior checks, and a
# fault of the evaluator must stay an infrastructure error.

WITH_TLC = (
    "EXTENDS Naturals, Sequences, Integers, FiniteSets",
    "EXTENDS Naturals, Sequences, Integers, FiniteSets, TLC",
)
FAITHFUL_INIT = 'Init == V3 = [t \\in Task |-> "Waiting"]'
FAITHFUL_NEXT = "Next == \\E t"
FAITHFUL_SPEC = "Spec == Init /\\ [][Next]_<<V1, V2, V3>>"
SOURCE = "upstream/spec/aiorwlock.tla"
SOURCE_INIT = 'LockInit == Lock = [t \\in Task |-> "Waiting"]'
TWO_TASKS = "Cardinality(Task) = 2"
#: An auxiliary variable selects the full-graph comparison.
AUXILIARY_VARIABLE = (
    ("          V3\n", "          V3, aux\n"),
    (FAITHFUL_SPEC, "Spec == Init /\\ [][Next]_<<V1, V2, V3, aux>>"),
    ("UNCHANGED <<V1, V2, V3>>", "UNCHANGED <<V1, V2, V3, aux>>"),
)


def _narrow_own_configuration(submission: Path) -> None:
    """Give the candidate configuration one task. The hidden scope has two."""

    config = submission / "Solution.cfg"
    text = config.read_text(encoding="utf-8")
    assert "Task = {t1, t2}" in text
    config.write_text(text.replace("Task = {t1, t2}", "Task = {t1}"), encoding="utf-8")


def _assert_candidate_fault(result) -> None:
    """Both behavior checks fail, and the fault is recorded as the candidate's."""

    verdicts = _verdicts(result)
    assert result.infrastructure_error is None
    assert not result.passed
    for check in result.checks[3:]:
        assert verdicts[check.check.value] == "fail"
        assert check.diagnostics["verdict"] == "candidate_fault"
        assert check.summary == (
            "TLC could not evaluate the candidate under the comparison scope."
        )


def _task_with_changes(
    tmp_path: Path, changes: dict[str, tuple[tuple[str, str], ...]]
) -> Path:
    """Copy the task to a temporary directory and change some of its files.

    The copy models an evaluator-side fault or a task variant. Its manifest
    records the hash of the changed source file, so package validation still
    accepts the copy.
    """

    task = tmp_path / "task"
    shutil.copytree(TASK, task)
    for relative, replacements in changes.items():
        path = task / relative
        text = path.read_text(encoding="utf-8")
        for old, new in replacements:
            assert old in text, old
            text = text.replace(old, new, 1)
        path.write_text(text, encoding="utf-8")
    source = task / SOURCE
    manifest = task / "hidden-eval-data/manifest.yaml"
    manifest.write_text(
        re.sub(
            r"(- source_path: spec/aiorwlock\.tla\n  sha256: )[0-9a-f]{64}",
            rf"\g<1>{hashlib.sha256(source.read_bytes()).hexdigest()}",
            manifest.read_text(encoding="utf-8"),
        ),
        encoding="utf-8",
    )
    return task


def test_candidate_tlc_error_is_a_candidate_failure(tmp_path: Path) -> None:
    """An Assert that fails in the candidate is not an evaluator fault."""

    submission = _candidate(
        tmp_path,
        "assert-false",
        WITH_TLC,
        (FAITHFUL_INIT, 'Init == Assert(FALSE, "candidate fault") /\\ ' + FAITHFUL_INIT[8:]),
    )
    result = score_task(TASK, submission, _toolchain())

    assert _verdicts(result)["execution"] == "fail"
    _assert_candidate_fault(result)


@pytest.mark.parametrize(
    ("site", "guard"),
    [
        ("init", f'Assert(~({TWO_TASKS}), "hidden scope")'),
        ("next", f'Assert(~({TWO_TASKS}), "hidden scope")'),
        ("next", f"(1 \\div (IF {TWO_TASKS} THEN 0 ELSE 1)) = 1"),
    ],
    ids=["init-assert", "next-assert", "next-division-by-zero"],
)
def test_candidate_fault_outside_its_own_configuration_fails_behavior(
    tmp_path: Path, site: str, guard: str
) -> None:
    """The execution check uses the candidate configuration, not the hidden one.

    A candidate can therefore pass execution and still fail to evaluate under
    the comparison scope. In TLA+ Tools 1.7.4, the three faults stop TLC with
    the exit statuses 75, 14, and 255.
    """

    if site == "init":
        change = (FAITHFUL_INIT, f"Init == ({guard}) /\\ " + FAITHFUL_INIT[8:])
    else:
        change = (FAITHFUL_NEXT, f"Next == ({guard}) /\\ \\E t")
    submission = _candidate(tmp_path, "hidden-scope-fault", WITH_TLC, change)
    _narrow_own_configuration(submission)
    result = score_task(TASK, submission, _toolchain())

    assert _verdicts(result)["execution"] == "pass"
    _assert_candidate_fault(result)


def test_interface_next_outside_the_specification_fails_behavior(
    tmp_path: Path,
) -> None:
    """The execution check runs the configured Spec, and the comparison runs Next."""

    submission = _candidate(
        tmp_path,
        "decoupled-next",
        WITH_TLC,
        (FAITHFUL_NEXT, "RealNext == \\E t"),
        (FAITHFUL_SPEC, "Spec == Init /\\ [][RealNext]_<<V1, V2, V3>>"),
        ("THEOREM", 'Next == Assert(FALSE, "interface only") /\\ RealNext\n\nTHEOREM'),
    )
    result = score_task(TASK, submission, _toolchain())

    assert _verdicts(result)["execution"] == "pass"
    _assert_candidate_fault(result)


def test_candidate_fault_in_the_graph_comparison_fails_behavior(
    tmp_path: Path,
) -> None:
    submission = _candidate(
        tmp_path,
        "graph-fault",
        WITH_TLC,
        *AUXILIARY_VARIABLE,
        (
            FAITHFUL_INIT,
            f'Init == Assert(~({TWO_TASKS}), "hidden scope") /\\ aux = 0 /\\ '
            + FAITHFUL_INIT[8:],
        ),
        (FAITHFUL_NEXT, "Next == UNCHANGED aux /\\ \\E t"),
    )
    _narrow_own_configuration(submission)
    result = score_task(TASK, submission, _toolchain())

    assert _verdicts(result)["execution"] == "pass"
    _assert_candidate_fault(result)


def test_source_fault_stays_an_infrastructure_error(tmp_path: Path) -> None:
    """A fault of the scoring reference is not a candidate failure.

    The faithful candidate runs alone without a fault, so the source does not
    need to run alone.
    """

    task = _task_with_changes(
        tmp_path,
        {
            SOURCE: (
                (
                    SOURCE_INIT,
                    f"LockInit == (1 \\div (IF {TWO_TASKS} THEN 0 ELSE 1)) = 1 /\\ "
                    + SOURCE_INIT[12:],
                ),
            )
        },
    )
    result = score_task(task, FAITHFUL, _toolchain())

    assert result.infrastructure_error == "required_behavior, extra_behavior"
    attribution = result.checks[3].diagnostics["attribution"]
    assert attribution["candidate_alone"]["verdict"] == "pass"
    assert attribution["source_alone"] is None


def test_wrapper_fault_stays_an_infrastructure_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A fault in the generated wrapper is the evaluator's fault.

    The injected expression parses without any EXTENDS and fails only when TLC
    evaluates it, so both module runs reach the fault.
    """

    import tla_agent_bench.tla.behavior as behavior

    refinement = behavior.render_refinement_wrapper
    graph = behavior.render_graph_wrapper
    fault = "(CHOOSE x \\in {} : TRUE) = 0"
    monkeypatch.setattr(
        behavior,
        "render_refinement_wrapper",
        lambda **kw: refinement(**kw).replace("Init ==\n", f"Init ==\n    /\\ {fault}\n", 1),
    )
    monkeypatch.setattr(
        behavior,
        "render_graph_wrapper",
        lambda **kw: graph(**kw).replace("GraphInit == ", f"GraphInit == {fault} /\\ ", 1),
    )
    result = score_task(TASK, FAITHFUL, _toolchain())

    assert result.infrastructure_error == "required_behavior, extra_behavior"
    attribution = result.checks[3].diagnostics["attribution"]
    assert attribution["candidate_alone"]["verdict"] == "specification_fault"
    assert attribution["source_alone"]["verdict"] == "specification_fault"


def test_fault_from_the_label_binding_stays_an_infrastructure_error(
    tmp_path: Path,
) -> None:
    """The comparison rewrites a label alias to the source literal.

    The candidate spells label alias O2 as "waiting" and also uses that
    literal in a function domain. The rewrite to the source spelling
    "Waiting" then breaks the function application. The evaluator caused that
    fault, so the candidate runs alone without the rewrite and is not blamed.
    """

    task = _task_with_changes(
        tmp_path,
        {
            SOURCE: (("LockInit ==", 'WaitLabel == "Waiting"\nLockInit =='),),
            "hidden-eval-data/source-adapter.yaml": (("  TypeOK: O1\n", "  TypeOK: O1\n  WaitLabel: O2\n"),),
            "task-input/interface.yaml": (("- O1\n", "- O1\n- O2\n"),),
        },
    )
    graph_path = (
        *AUXILIARY_VARIABLE,
        (FAITHFUL_INIT, "Init == aux = 0 /\\ V3 = [t \\in Task |-> O2]"),
    )
    own_label = (
        ('{"Read", "Write", "WriteRead", "Waiting", "Finished"}', '{"Read", "Write", "WriteRead", O2, "Finished"}'),
        ('V3[t] \\in {"Waiting"}', "V3[t] \\in {O2}"),
        ('V3[t] \\in {"Waiting"}', "V3[t] \\in {O2}"),
        ("O1 == /\\ V3", 'O2 == "waiting"\nRank == [s \\in {"waiting", "Read", "Write", "WriteRead", "Finished"} |-> 0]\n\nO1 == /\\ V3'),
    )
    control = _candidate(
        tmp_path, "label-control", *graph_path, *own_label,
        (FAITHFUL_NEXT, "Next == UNCHANGED aux /\\ \\E t"),
    )
    submission = _candidate(
        tmp_path, "label-literal", *graph_path, *own_label,
        (FAITHFUL_NEXT, "Next == UNCHANGED aux /\\ (\\A u \\in Task : Rank[V3[u]] = 0) /\\ \\E t"),
    )
    faulty = _candidate(
        tmp_path, "label-fault", WITH_TLC, *graph_path, *own_label,
        (FAITHFUL_NEXT, 'Next == UNCHANGED aux /\\ Assert(FALSE, "fault") /\\ \\E t'),
    )

    assert score_task(task, control, _toolchain()).passed
    result = score_task(task, submission, _toolchain())
    assert result.infrastructure_error == "required_behavior, extra_behavior"
    attribution = result.checks[3].diagnostics["attribution"]
    assert attribution["candidate_alone"]["verdict"] == "pass"
    # A fault that does not need the rewrite still counts.
    _assert_candidate_fault(score_task(task, faulty, _toolchain()))


@pytest.mark.parametrize("auxiliary", [False, True])
@pytest.mark.parametrize("empty_constraint", [False, True])
def test_candidate_constraint_cannot_hide_extra_behavior(
    tmp_path: Path, auxiliary: bool, empty_constraint: bool
) -> None:
    """The candidate can announce termination while a node is still active."""
    task = ROOT / "dataset/tasks/asynchronous-termination-abstraction"
    if auxiliary:
        # Keep the full-graph control small while exercising the same predicate.
        task = shutil.copytree(task, tmp_path / task.name)
        (task / "hidden-eval-data/behavior.cfg").write_text(
            "CONSTANT N = 1\n", encoding="utf-8"
        )
    source = task / "upstream/specifications/ewd998/AsyncTerminationDetection.tla"
    candidate = rewrite_source_as_candidate(
        source.read_text(encoding="utf-8"), load_behavior_contract(task)
    )
    assert "\nNext ==" in candidate and "O10 == StateConstraint" in candidate
    candidate = candidate.replace(
        "\nNext ==", "\nNext ==\n  \\/ (V3' = TRUE /\\ UNCHANGED <<V1, V2>>)", 1
    )
    if empty_constraint:
        candidate, count = re.subn(r"(?m)^O10 ==.*$", "O10 == V1 # V1", candidate)
        assert count == 1
    if auxiliary:
        candidate = _with_auxiliary_state(candidate)
    submission = tmp_path / "early-termination"
    submission.mkdir()
    (submission / "Solution.tla").write_text(candidate, encoding="utf-8")
    # G2/G3 use a finite run independent of the candidate's O10.
    (submission / "Solution.cfg").write_text(
        "INIT Init\nNEXT Next\nCONSTANT N = 1\nCONSTRAINT StateConstraint\nCHECK_DEADLOCK FALSE\n",
        encoding="utf-8",
    )
    (submission / "submission.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "entry_module": "Solution",
                "configurations": ["Solution.cfg"],
                "auxiliary_files": [],
            }
        ),
        encoding="utf-8",
    )
    verdicts = _verdicts(score_task(task, submission, _toolchain()))
    assert verdicts == {
        c.value: "fail" if c == Check.EXTRA_BEHAVIOR else "pass" for c in Check
    }


def _with_auxiliary_state(candidate: str) -> str:
    """Keep all visible steps and force comparison through graph projection."""
    markers = ("\nVARIABLES", "\nInit ==", "\nNext ==", "\nSpec ==")
    assert all(key in candidate for key in markers)
    return (
        candidate.replace("\nVARIABLES", "\nVARIABLE Aux\nVARIABLES", 1)
        .replace("\nInit ==", "\nBaseInit ==", 1)
        .replace("\nNext ==", "\nBaseNext ==", 1)
        .replace(
            "\nSpec ==",
            "\nInit == BaseInit /\\ Aux = 0\nNext == BaseNext /\\ UNCHANGED Aux\n\nSpec ==",
            1,
        )
    )


ARMONIK = ROOT / "dataset/tasks/armonik-object-processing-1"
RENAMED_LABELS = (
    ROOT / "tests/fixtures/submissions/armonik-object-processing-1-renamed-labels"
)


def test_interface_named_state_labels_compare_by_name() -> None:
    """A faithful candidate spells the alias-named state labels its own way.

    The prompt names each lifecycle state only through an alias such as
    ``O12``. The comparison binds each alias to the source literal, so the
    spelling alone cannot fail a faithful candidate.
    """

    result = score_task(ARMONIK, RENAMED_LABELS, _toolchain())

    assert _verdicts(result) == {check.value: "pass" for check in Check}


@pytest.mark.parametrize("collision", [False, True])
def test_symbolic_labels_ignore_comments_but_preserve_distinctions(
    tmp_path: Path, collision: bool
) -> None:
    submission = tmp_path / "labels"
    shutil.copytree(RENAMED_LABELS, submission)
    module = submission / "Solution.tla"
    text = module.read_text(encoding="utf-8")
    if collision:
        # O9 and O11 represent distinct lifecycle states.
        assert 'O9 == "finalized"' in text and 'O11 == "registered"' in text
        text = text.replace('O11 == "registered"', 'O11 == "finalized"')
    else:
        text, count = re.subn(r'(?m)^(O\d+ == "[^"]+")$', r'\1 (* label *)', text)
        assert count == 6
    module.write_text(text, encoding="utf-8")
    verdicts = _verdicts(score_task(ARMONIK, submission, _toolchain()))
    for check in Check:
        reject = collision and check in {Check.REQUIRED_BEHAVIOR, Check.EXTRA_BEHAVIOR}
        assert verdicts[check.value] == ("fail" if reject else "pass"), verdicts


def test_symbolic_label_binding_keeps_a_behaviour_difference(
    tmp_path: Path,
) -> None:
    """The label binding does not hide a different transition relation."""

    submission = tmp_path / "permissive"
    shutil.copytree(RENAMED_LABELS, submission)
    module = submission / "Solution.tla"
    source = module.read_text(encoding="utf-8")
    old = "    /\\ O /= {} /\\ O \\subseteq O18\n"
    assert old in source
    module.write_text(
        source.replace(old, "    /\\ O /= {} /\\ O \\subseteq (O18 \\union O21)\n", 1),
        encoding="utf-8",
    )

    result = score_task(ARMONIK, submission, _toolchain())

    assert _verdicts(result)["required_behavior"] == "pass"
    assert _verdicts(result)["extra_behavior"] == "fail"


def test_stuttering_candidate_fails_multiple_state(tmp_path: Path) -> None:
    """One distinct state proves nothing, so the candidate is vacuous."""

    submission = _candidate(
        tmp_path,
        "stutter-only",
        (
            "Next == \\E t \\in Task: A1(t) \\/ A2(t) "
            "\\/ A3(t) \\/ A4(t) \\/ A5",
            "Next == UNCHANGED <<V1, V2, V3>>",
        ),
    )
    result = score_task(TASK, submission, _toolchain())

    verdicts = _verdicts(result)
    assert not result.passed
    assert result.infrastructure_error is None
    assert verdicts["execution"] == "pass"
    assert verdicts["multiple_state"] == "fail"
    assert result.metrics["tlc_distinct_states"] == 1


def test_unparsable_candidate_fails_every_later_check(tmp_path: Path) -> None:
    """A package SANY rejects fails the later checks as a candidate failure.

    It must not report an infrastructure error. Nothing about the evaluator
    went wrong.
    """

    submission = _candidate(
        tmp_path,
        "unparsable",
        (
            'Init == V3 = [t \\in Task |-> "Waiting"] /\\ V1 = 0 /\\ V2 = 0',
            'Init == V3 = [t \\in Task |-> "Waiting"] /\\ V1 = 0 /\\ V2 = 0'
            "\nBroken ===== \\/",
        ),
    )
    result = score_task(TASK, submission, _toolchain())

    assert not result.passed
    assert result.infrastructure_error is None
    assert _verdicts(result) == {check.value: "fail" for check in Check}
    assert all(
        check.checks_run == 0
        for check in result.checks
        if check.check is not Check.PACKAGE_BUILD
    )


def test_committed_interface_task_reaches_every_check(tmp_path: Path) -> None:
    """A task that states its interface in `task-input/interface.yaml` is ready for scoring.

    The evaluator used to read the manifest block only, so a task in the other
    shape reached no check at all. The reference candidate below is the pinned
    source module with only its module header renamed to `Solution`.
    """

    task_root = ROOT / "dataset/tasks/simple-resource-allocator"
    source_text = (
        task_root / "upstream/specifications/allocator/SimpleAllocator.tla"
    ).read_text(encoding="utf-8")
    submission = tmp_path / "reference"
    submission.mkdir()
    contract = load_behavior_contract(task_root)
    candidate_text = rewrite_source_as_candidate(source_text, contract)
    (submission / "Solution.tla").write_text(
        candidate_text, encoding="utf-8"
    )
    (submission / "Solution.cfg").write_text(
        "INIT Init\nNEXT Next\n\n"
        + (task_root / "task-input/configurations/small.cfg").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (submission / "submission.json").write_text(
        '{"entry_module": "Solution", "configurations": ["Solution.cfg"]}',
        encoding="utf-8",
    )

    interface = declared_interface(task_root)
    assert interface is not None
    # The generated operator alias keeps the declared nullary arity here.
    assert "TlaAgentBenchReservedOperator_O9 == O9" in (
        _candidate_interface_module(interface)
    )

    result = score_task(task_root, submission, _toolchain())

    assert _verdicts(result) == {check.value: "pass" for check in Check}
    assert result.passed


@pytest.mark.parametrize("auxiliary", [False, True])
def test_public_json_dependency_reaches_every_score_check(
    tmp_path: Path, auxiliary: bool
) -> None:
    """The evaluator uses the same public dependency that generation used."""

    task_root = ROOT / "dataset/tasks/alexander-dual-writes-vector-clock"
    source_text = (
        task_root
        / "upstream/dual-writes/vector_clock/dual_writes_vector_clock.tla"
    ).read_text(encoding="utf-8")
    contract = load_behavior_contract(task_root)
    submission = tmp_path / "reference-with-public-json"
    submission.mkdir()
    candidate = rewrite_source_as_candidate(source_text, contract)
    if auxiliary:
        candidate = _with_auxiliary_state(candidate)
    (submission / "Solution.tla").write_text(candidate, encoding="utf-8")
    (submission / "Solution.cfg").write_text(
        "INIT Init\nNEXT Next\n\n"
        + (task_root / "task-input/configurations/small.cfg").read_text(
            encoding="utf-8"
        ),
        encoding="utf-8",
    )
    (submission / "Json.tla").write_bytes(
        (task_root / "task-input/files/Json.tla").read_bytes()
    )
    (submission / "submission.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "entry_module": "Solution",
                "configurations": ["Solution.cfg"],
                "auxiliary_files": ["Json.tla"],
            }
        )
        + "\n",
        encoding="utf-8",
    )

    result = score_task(task_root, submission, _toolchain())

    assert _verdicts(result) == {check.value: "pass" for check in Check}
    assert result.passed


# --- Infrastructure errors stay distinct from protocol failures -------------


@pytest.mark.parametrize(
    ("record", "verdict"),
    [
        ({"verdict": "pass"}, "pass"),
        ({"verdict": "behavior_mismatch"}, "fail"),
        ({"verdict": "candidate_fault"}, "fail"),
        ({"verdict": "resource_limit"}, "resource_limit"),
        ({"verdict": "timeout"}, "resource_limit"),
        ({"verdict": "infrastructure_error"}, "infrastructure_error"),
        ({}, "infrastructure_error"),
        (None, "infrastructure_error"),
    ],
)
def test_behavior_verdict_maps_to_one_check_verdict(
    record: dict | None, verdict: str
) -> None:
    behavior = {"checks": {"source_behavior_in_candidate": record}}
    check = _behavior_check(Check.REQUIRED_BEHAVIOR, "source_behavior_in_candidate", behavior)

    assert check.verdict == verdict
    assert check.passed is (verdict == "pass")


def test_absent_direction_record_is_an_infrastructure_error() -> None:
    """A missing check result never becomes a silent pass."""

    check = _behavior_check(Check.EXTRA_BEHAVIOR, "candidate_behavior_in_source", {})

    assert check.verdict == "infrastructure_error"
    assert not check.passed


def test_resource_limit_is_a_public_gate_failure() -> None:
    check = _behavior_check(
        Check.EXTRA_BEHAVIOR,
        "candidate_behavior_in_source",
        {
            "checks": {
                "candidate_behavior_in_source": {
                    "verdict": "resource_limit",
                    "resource_limit": "max_product_states",
                }
            }
        },
    )

    public = redact_result(
        {
            "schema_version": "4.0",
            "checks": [check.model_dump(mode="json")],
        }
    )

    assert check.verdict == "resource_limit"
    assert not check.passed
    assert public["checks"][0]["verdict"] == "resource_limit"
    assert public["checks"][0]["passed"] is False


def test_redaction_keeps_verdicts_and_drops_diagnostics() -> None:
    private = {
        "schema_version": "2.0",
        "task_id": "example",
        "passed": False,
        "infrastructure_error": "extra_behavior",
        "checks": [
            CheckResult(
                check=Check.EXTRA_BEHAVIOR,
                passed=False,
                verdict="infrastructure_error",
                checks_run=1,
                summary="The evaluator could not complete this comparison.",
                diagnostics={"tlc": {"stdout_tail": "/private/evaluator/path"}},
            ).model_dump(mode="json")
        ],
    }

    public = redact_result(private)

    assert public["infrastructure_error"] == "extra_behavior"
    assert public["checks"] == [
        {
            "check": "extra_behavior",
            "passed": False,
            "verdict": "infrastructure_error",
            "checks_run": 1,
            "summary": "The evaluator could not complete this comparison.",
        }
    ]
    assert "diagnostics" not in public["checks"][0]


# --- Operators that read or control the model checker ----------------------

_WITH_TLC = (
    "EXTENDS Naturals, Sequences, Integers, FiniteSets",
    "EXTENDS Naturals, Sequences, Integers, FiniteSets, TLC",
)
#: A writer enters while a reader holds the lock, which the source forbids.
_EXTRA_WRITER = ("A2(t) == /\\ Unlocked\n", "A2(t) == /\\ ~Wlocked\n")
_NEXT = "Next == \\E t \\in Task: A1(t) \\/ A2(t) \\/ A3(t) \\/ A4(t) \\/ A5"


@pytest.mark.parametrize(
    "replacements",
    (
        # TLC stops with success before it reaches the extra step.
        (
            _EXTRA_WRITER,
            (_NEXT, 'Next == (V1 + V2 = 0 => TLCSet("exit", TRUE)) /\\ \\E t'
            + _NEXT.removeprefix("Next == \\E t")),
        ),
        # The level is never this large in the search, but a behavior can be
        # longer, so the candidate permits the extra step.
        (
            (
                _NEXT,
                _NEXT + '\n        \\/ (TLCGet("level") > 1000 /\\ V1\' = 9'
                " /\\ UNCHANGED <<V2, V3>>)",
            ),
        ),
        # Two equal functions print differently. The added step is empty when TLC
        # generates it and present when TLC only checks a source step.
        (
            (
                _NEXT,
                "first == CHOOSE t \\in Task : TRUE\n"
                "other == CHOOSE t \\in Task \\ {first} : TRUE\n"
                "Mirror(f) == (other :> f[other]) @@ (first :> f[first])\n"
                "Printed == \\E v \\in 0..3, w \\in 0..2, f \\in [Task -> "
                '{"Read", "Write", "WriteRead", "Waiting", "Finished"}] :\n'
                "    /\\ V1' = v /\\ V2' = w /\\ V3' = Mirror(f)\n"
                "    /\\ ToString(V3') # ToString(Mirror(f))\n"
                "Next == Printed \\/ \\E t \\in Task: "
                "A1(t) \\/ A2(t) \\/ A3(t) \\/ A5",
            ),
        ),
    ),
    ids=("exit", "level", "printed-form"),
)
def test_a_wrong_candidate_cannot_pass_through_the_checker(
    tmp_path: Path, replacements: tuple[tuple[str, str], ...]
) -> None:
    submission = _candidate(tmp_path, "checker", _WITH_TLC, *replacements)

    result = score_task(TASK, submission, _toolchain(), workers=1)

    assert result.passed is False
    assert result.infrastructure_error is None
    if "exit" in str(replacements):
        # The execution check must refuse it too, and not only the comparison.
        assert _verdicts(result)["execution"] == "fail"


def test_a_refusal_in_the_graph_comparison_counts_against_the_candidate(
    tmp_path: Path,
) -> None:
    """An auxiliary variable selects the graph comparison."""

    submission = _candidate(
        tmp_path,
        "graph",
        _WITH_TLC,
        ("          V3\n", "          V3, aux\n"),
        ("Init == V3", "Init == aux = 0 /\\ V3"),
        ("UNCHANGED <<V1, V2, V3>>", "UNCHANGED <<V1, V2, V3, aux>>"),
        (
            _NEXT,
            "Next == /\\ aux' = IF TLCGet(\"level\") > 0 THEN 0 ELSE 1\n"
            "        /\\ \\E t" + _NEXT.removeprefix("Next == \\E t"),
        ),
        ("[][Next]_<<V1, V2, V3>>", "[][Next]_<<V1, V2, V3, aux>>"),
    )

    result = score_task(TASK, submission, _toolchain(), workers=1)

    assert {check.diagnostics.get("verdict") for check in result.checks[3:]} == {
        "candidate_fault"
    }
    assert result.infrastructure_error is None


def test_a_search_level_invariant_passes_every_check(tmp_path: Path) -> None:
    submission = _candidate(
        tmp_path,
        "level-invariant",
        _WITH_TLC,
        ("Rlocked ==", 'LevelBound == TLCGet("level") < 50\nRlocked =='),
    )
    config = submission / "Solution.cfg"
    config.write_text(
        config.read_text(encoding="utf-8") + "    LevelBound\n", encoding="utf-8"
    )

    result = score_task(TASK, submission, _toolchain(), workers=1)

    assert set(_verdicts(result).values()) == {"pass"}
