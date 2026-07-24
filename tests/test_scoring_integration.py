import os
import re
import shutil
from pathlib import Path

import pytest

from tla_agent_bench.scoring import (
    _candidate_interface_module,
    _candidate_inclusion_module,
    _copy_tree_without_overwrite,
    _declared_tla_variables,
    _deterministic_distinct_states,
    _oracle_refinement_config,
    _oracle_refinement_module,
    _positive_trace_action_counts,
    _rename_tla_module,
    _rewrite_hidden_vars,
    score_task,
)
from tla_agent_bench.traces import TraceStep, TraceWitness
from tla_agent_bench.toolchain import TlaToolchain
from tla_agent_bench.validation import (
    ValidationFailure,
    validate_task_package,
)

ROOT = Path(__file__).resolve().parents[1]


def _without_candidate_tag(source: str) -> str:
    """Remove the fixed, non-observable compatibility variable from 2PC."""
    source = source.replace(
        "VARIABLES rmState, tmState, tmPrepared, msgs, candidateTag",
        "VARIABLES rmState, tmState, tmPrepared, msgs",
    )
    source = source.replace(
        "vars == <<rmState, tmState, tmPrepared, msgs, candidateTag>>",
        "vars == <<rmState, tmState, tmPrepared, msgs>>",
    )
    source = source.replace("  /\\ candidateTag = 0\n", "")
    source = source.replace(", candidateTag>>", ">>")
    return source


def test_candidate_interface_sany_rejects_comment_only_required_name(
    tmp_path: Path,
) -> None:
    task = validate_task_package(ROOT / "dataset/tasks/chang-roberts-election")
    source = (
        ROOT / "examples/submissions/chang-roberts-election/direct/Solution.tla"
    ).read_text(encoding="utf-8")
    (tmp_path / "Solution.tla").write_text(
        source.replace("Safety == TypeOK", r"\* Safety == TypeOK"),
        encoding="utf-8",
    )
    (tmp_path / "CandidateInterface.tla").write_text(
        _candidate_interface_module(task),
        encoding="utf-8",
    )
    result = _toolchain().sany("CandidateInterface.tla", tmp_path)
    assert result.exit_code == 0
    assert "Semantic errors:" in result.stdout + result.stderr


def test_candidate_interface_sany_rejects_wrong_action_arity(
    tmp_path: Path,
) -> None:
    task = validate_task_package(ROOT / "dataset/tasks/chang-roberts-election")
    source = (
        ROOT / "examples/submissions/chang-roberts-election/direct/Solution.tla"
    ).read_text(encoding="utf-8")
    source = source.replace("Start(n) ==", "Start(n, q) ==")
    (tmp_path / "Solution.tla").write_text(source, encoding="utf-8")
    (tmp_path / "CandidateInterface.tla").write_text(
        _candidate_interface_module(task),
        encoding="utf-8",
    )
    assert "Semantic errors:" in (
        _toolchain().sany("CandidateInterface.tla", tmp_path).stdout
    )


def test_completed_positive_trace_proves_exact_action_coverage() -> None:
    positive = TraceWitness(
        witness_id="positive-chain",
        kind="positive",
        description="A completed two-step trace.",
        steps=[
            TraceStep(action="Send", arguments=["p0"], post={}),
            TraceStep(action="Deliver", arguments=["p0"], post={}),
            TraceStep(action="Deliver", arguments=["p0"], post={}),
        ],
    )
    negative = positive.model_copy(
        update={"witness_id": "negative-chain", "kind": "negative"}
    )

    assert _positive_trace_action_counts(positive, completed=True) == {
        "Send": 1,
        "Deliver": 2,
    }
    assert _positive_trace_action_counts(positive, completed=False) == {}
    assert _positive_trace_action_counts(negative, completed=True) == {}


def test_state_metric_excludes_partial_counterexamples_and_simulations() -> None:
    checks = [
        (
            None,
            True,
            {
                "exit_code": 0,
                "timed_out": False,
                "strategy": "exhaustive",
                "distinct_states": 101,
            },
        ),
        (
            None,
            False,
            {
                "exit_code": 12,
                "timed_out": False,
                "strategy": "exhaustive",
                "distinct_states": 37,
            },
        ),
        (
            None,
            True,
            {
                "exit_code": 0,
                "timed_out": False,
                "strategy": "simulate",
                "distinct_states": 53,
            },
        ),
        (
            None,
            False,
            {
                "exit_code": None,
                "timed_out": True,
                "strategy": "exhaustive",
                "distinct_states": 19,
            },
        ),
    ]

    assert _deterministic_distinct_states(checks) == 101


def _toolchain() -> TlaToolchain:
    configured = os.environ.get("TLAPLUS_JAR")
    jar = Path(configured) if configured else ROOT / "tools/tla2tools.jar"
    if not jar.is_file():
        pytest.skip("run scripts/fetch-tools to enable TLC integration tests")
    return TlaToolchain(jar)


def test_oracle_refinement_artifacts_are_well_formed(tmp_path: Path) -> None:
    source = "---- MODULE Solution ----\nVARIABLE x\n====\n"
    assert "MODULE Golden" in _rename_tla_module(source, "Golden")
    module = _oracle_refinement_module(["x", "y"])
    assert (
        "G == INSTANCE Golden WITH x <- x, y <- y"
    ) in module
    assert "observableVars == <<x, y>>" in module
    assert "RefinesGolden == G!Init /\\ [][G!Next]_observableVars" in module
    assert "G!Spec" not in module
    inclusion = _candidate_inclusion_module(["x", "y"])
    assert "EXTENDS Golden" in inclusion
    assert "C == INSTANCE Candidate WITH x <- x, y <- y" in inclusion
    assert "observableVars == <<x, y>>" in inclusion
    assert "IncludesCandidate == C!Init /\\ [][C!Next]_observableVars" in inclusion
    assert "C!Spec" not in inclusion
    assert _declared_tla_variables("VARIABLES x, y,\n          z\n\nvars == x") == {
        "x",
        "y",
        "z",
    }
    assert _declared_tla_variables("VARIABLE x\nVARIABLE y\n") == {"x", "y"}
    assert _declared_tla_variables("VARIABLES x, tuple[1]\n") is None

    hidden = """---------------- MODULE Check ----------------
EXTENDS Solution
HiddenVars ==
    <<phase, messages>>
FairSpec == Init /\\ [][Next]_HiddenVars
===========================================================
"""
    rewritten_hidden = _rewrite_hidden_vars(
        hidden, {"phase", "messages", "acceptedFence"}
    )
    assert "HiddenVars == <<acceptedFence, messages, phase>>" in rewritten_hidden
    assert "<<phase, messages>>" not in rewritten_hidden

    config = tmp_path / "small.cfg"
    config.write_text(
        "CONSTANT N = 2\n"
        "CONSTRAINT Bound\n"
        "SPECIFICATION CandidateSpec\n"
        "INVARIANT Safety\n"
        "PROPERTY Liveness\n"
        "CHECK_DEADLOCK TRUE\n",
        encoding="utf-8",
    )
    rewritten = _oracle_refinement_config(config)
    assert "CONSTANT N = 2" in rewritten
    assert "CONSTRAINT Bound" in rewritten
    assert "CandidateSpec" not in rewritten
    assert "INVARIANT Safety" not in rewritten
    assert rewritten.endswith(
        "SPECIFICATION Spec\nPROPERTY RefinesGolden\nCHECK_DEADLOCK FALSE\n"
    )


def test_task_public_copy_allows_only_identical_submission_copy(
    tmp_path: Path,
) -> None:
    public = tmp_path / "public"
    destination = tmp_path / "submission"
    public.mkdir()
    destination.mkdir()
    (public / "Library.tla").write_text("---- MODULE Library ----\n====\n")
    (destination / "Library.tla").write_text("---- MODULE Library ----\n====\n")

    _copy_tree_without_overwrite(
        public,
        destination,
        allow_identical=True,
    )

    (destination / "Library.tla").write_text(
        "---- MODULE Library ----\nChanged == TRUE\n====\n"
    )
    with pytest.raises(ValidationFailure, match="collides"):
        _copy_tree_without_overwrite(
            public,
            destination,
            allow_identical=True,
        )


def test_golden_submission_passes_every_gate() -> None:
    result = score_task(
        ROOT / "dataset/tasks/transaction-commit",
        ROOT / "examples/submissions/transaction-commit/direct",
        _toolchain(),
    )
    assert result.passed
    assert len(result.gates) == 10
    assert all(gate.passed for gate in result.gates)


def test_equivalent_private_golden_passes_refinement_both_ways(
    tmp_path: Path,
) -> None:
    task = tmp_path / "transaction-commit"
    shutil.copytree(ROOT / "dataset/tasks/transaction-commit", task)
    submission = tmp_path / "submission"
    shutil.copytree(
        ROOT / "examples/submissions/transaction-commit/direct",
        submission,
    )
    solution = submission / "Solution.tla"
    solution.write_text(
        _without_candidate_tag(solution.read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    private_golden = task / "evaluator/golden"
    shutil.rmtree(private_golden)
    private_golden.mkdir()
    shutil.copy2(
        solution,
        private_golden / "Solution.tla",
    )
    result = score_task(task, submission, _toolchain())
    gates = {gate.gate: gate for gate in result.gates}
    assert result.passed
    assert gates["under_specification"].checks_run == 2
    assert gates["over_specification"].checks_run == 2


def test_equivalent_submission_may_rename_oracle_auxiliary_state(
    tmp_path: Path,
) -> None:
    task = ROOT / "dataset/tasks/transaction-commit"
    source_submission = (
        ROOT
        / "examples/submissions/transaction-commit/direct"
    )
    submission = tmp_path / "renamed-auxiliary"
    shutil.copytree(source_submission, submission)
    solution = submission / "Solution.tla"
    solution.write_text(
        solution.read_text(encoding="utf-8").replace(
            "candidateTag", "historyFlag"
        ),
        encoding="utf-8",
    )

    result = score_task(task, submission, _toolchain())
    over_specification = next(
        gate for gate in result.gates if gate.gate == "over_specification"
    )
    assert result.passed
    assert over_specification.passed
    assert any(
        diagnostic.get("skipped") == "oracle_auxiliary_state"
        for diagnostic in over_specification.diagnostics.values()
    )


def test_private_golden_refinement_rejects_extra_behavior(tmp_path: Path) -> None:
    task = tmp_path / "transaction-commit"
    shutil.copytree(ROOT / "dataset/tasks/transaction-commit", task)
    private_golden = task / "evaluator/golden"
    shutil.rmtree(private_golden)
    private_golden.mkdir()
    golden = ROOT / "examples/submissions/transaction-commit/direct"

    submission = tmp_path / "permissive"
    shutil.copytree(golden, submission)
    source = _without_candidate_tag(
        (submission / "Solution.tla").read_text(encoding="utf-8")
    )
    (private_golden / "Solution.tla").write_text(source, encoding="utf-8")
    source = source.replace(
        '  /\\ Prep(r) \\in msgs\n  /\\ tmPrepared\' = tmPrepared \\cup {r}',
        "  /\\ tmPrepared' = tmPrepared \\cup {r}",
    )
    (submission / "Solution.tla").write_text(source, encoding="utf-8")

    result = score_task(task, submission, _toolchain())
    gate = next(
        item for item in result.gates if item.gate == "over_specification"
    )
    assert not gate.passed
    assert gate.diagnostics["builtin-0"]["oracle_refinement"]
    assert gate.diagnostics["builtin-0"]["exit_code"] != 0


def test_stutter_only_submission_is_rejected(tmp_path: Path) -> None:
    submission = tmp_path / "stutter-only"
    shutil.copytree(
        ROOT / "examples/submissions/transaction-commit/direct",
        submission,
    )
    solution = submission / "Solution.tla"
    source = solution.read_text(encoding="utf-8")
    source = re.sub(
        r"Init ==.*?\n\nTMRcvPrepared",
        "Init == FALSE\n\nTMRcvPrepared",
        source,
        flags=re.DOTALL,
    )
    solution.write_text(source, encoding="utf-8")
    result = score_task(
        ROOT / "dataset/tasks/transaction-commit",
        submission,
        _toolchain(),
    )
    assert not result.passed
    failed = {gate.gate for gate in result.gates if not gate.passed}
    assert {"non_vacuity", "positive_inclusion", "under_specification"} <= {
        gate.value for gate in failed
    }


def test_direct_tla_and_pluscal_pass_identically() -> None:
    results = [
        score_task(
            ROOT / "dataset/tasks/transaction-commit",
            ROOT / f"examples/submissions/transaction-commit/{mode}",
            _toolchain(),
        )
        for mode in ("direct", "pluscal")
    ]
    assert all(result.passed for result in results)
    assert [
        (gate.gate, gate.passed) for gate in results[0].gates
    ] == [
        (gate.gate, gate.passed) for gate in results[1].gates
    ]
