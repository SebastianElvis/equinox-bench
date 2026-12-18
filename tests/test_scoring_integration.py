"""The five-check evaluator, applied against the source module.

The check tests use one task whose source module is small, so the whole
bidirectional comparison finishes in a few seconds. The unit tests below need
no TLC at all.
"""

import json
import os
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
from tla_agent_bench.models import DeclaredInterface, TaskSpec
from tla_toolkit.toolchain import TlaToolchain
from tla_toolkit.semantics import Module
from tla_agent_bench.tla.behavior import (
    load_behavior_contract,
    ObservableBehaviorContract,
)
from tla_agent_bench.tla.controls import (
    BehaviorControl,
    control_next_definition,
)
from tla_agent_bench.tla.source_copy import copy_source_as_candidate
from tla_dataset_curator.behavior_suitability import write_control_submission
from tla_dataset_curator.calibrate_behavior_controls import (
    TARGET_CHECKS,
    Evidence,
    _initial_state,
    check_evidence,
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
        source.replace("Safety == TypeOK", r"\* Safety == TypeOK"),
        encoding="utf-8",
    )
    (tmp_path / "CandidateInterface.tla").write_text(
        _candidate_interface_module(interface),
        encoding="utf-8",
    )
    result = _toolchain().sany("CandidateInterface.tla", tmp_path)
    assert result.exit_code == 0
    assert "Semantic errors:" in result.stdout + result.stderr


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
    source = task_root / "upstream/specifications/allocator/SimpleAllocator.tla"
    submission = tmp_path / "reference"
    submission.mkdir()
    contract = load_behavior_contract(task_root)
    candidate_text = copy_source_as_candidate(source, contract)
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


def test_public_json_dependency_reaches_every_score_check(tmp_path: Path) -> None:
    """The evaluator uses the same public dependency that generation used."""

    task_root = ROOT / "dataset/tasks/alexander-dual-writes-vector-clock"
    source = (
        task_root
        / "upstream/dual-writes/vector_clock/dual_writes_vector_clock.tla"
    )
    public_json = task_root / "task-input/files/Json.tla"
    contract = load_behavior_contract(task_root)
    submission = tmp_path / "reference-with-public-json"
    submission.mkdir()
    (submission / "Solution.tla").write_text(
        copy_source_as_candidate(source, contract, modules=[public_json]),
        encoding="utf-8",
    )
    (submission / "Solution.cfg").write_text(
        "INIT Init\nNEXT Next\n\n"
        + (task_root / "task-input/configurations/small.cfg").read_text(
            encoding="utf-8"
        ),
        encoding="utf-8",
    )
    (submission / "Json.tla").write_bytes(
        public_json.read_bytes()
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


def test_the_source_copy_keeps_the_scope_of_a_negation(tmp_path: Path) -> None:
    """A moved bullet would change `~(A /\\ B)` to `(~A) /\\ B`."""

    source = tmp_path / "Protocol.tla"
    source.write_text(
        """---- MODULE Protocol ----
VARIABLE s
Init == s = FALSE
Next == s' = s
Safe == IF s THEN TRUE ELSE ~ /\\ TRUE
                              /\\ FALSE
====
""",
        encoding="utf-8",
    )
    candidate = copy_source_as_candidate(
        source,
        ObservableBehaviorContract(
            source_module="Protocol",
            variables=["V1"],
            source_variables={"s": "V1"},
        ),
    )
    (tmp_path / "Solution.tla").write_text(candidate, encoding="utf-8")
    (tmp_path / "Solution.cfg").write_text(
        "INIT Init\nNEXT Next\nINVARIANT Safe\n", encoding="utf-8"
    )

    result = _toolchain().tlc("Solution.tla", tmp_path, "Solution.cfg", 60)

    assert result.exit_code == 0


# --- Infrastructure errors stay distinct from protocol failures -------------


@pytest.mark.parametrize(
    ("record", "verdict"),
    [
        ({"verdict": "pass"}, "pass"),
        ({"verdict": "behavior_mismatch"}, "fail"),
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


# --- Negative controls through every check ----------------------------------


@pytest.mark.parametrize("control", list(BehaviorControl))
def test_each_negative_control_fails_its_target_behavior_check(
    tmp_path: Path, control: BehaviorControl
) -> None:
    """The control is an ordinary submission of an unchanged task package."""

    package = ROOT / "dataset/tasks/readers-writers-lock"
    task = load_model(package / "hidden-eval-data/manifest.yaml", TaskSpec)
    contract = load_behavior_contract(package)
    toolchain = _toolchain()
    definition = control_next_definition(
        control, contract, _initial_state(package, task, toolchain)
    )
    write_control_submission(tmp_path, package, task, next_definition=definition)

    result = score_task(package, tmp_path, toolchain)

    target = TARGET_CHECKS[control]
    (other,) = set(TARGET_CHECKS.values()) - {target}
    verdicts = _verdicts(result)
    assert verdicts[Check.PACKAGE_BUILD.value] == "pass"
    assert verdicts[Check.EXECUTION.value] == "pass"
    assert verdicts[target.value] == "fail"
    assert verdicts[other.value] == "pass"
    checks = {item.check: item.model_dump(mode="json") for item in result.checks}
    assert check_evidence(checks[target]) is Evidence.DIFFERENCE
