from tla_agent_bench.models import TaskSpec
from tla_agent_bench.traces import (
    TraceStep,
    TraceWitness,
    generate_positive_trace_monitor,
    trace_model_values,
)


def test_positive_trace_monitor_synchronizes_required_actions() -> None:
    witness = TraceWitness(
        witness_id="request-enter",
        kind="positive",
        description="A token holder requests and enters.",
        steps=[
            TraceStep(
                action="Request",
                arguments=["p0"],
                pre={"pc": r"[p \in Proc |-> node7]"},
                post={"pc": '[pc EXCEPT ![p0] = "waiting"]'},
            ),
            TraceStep(action="Enter", arguments=["p0"], post={"pc": '[pc EXCEPT ![p0] = "critical"]'}),
        ],
    )
    module = generate_positive_trace_monitor("PositiveRequestEnter", ["pc", "token"], witness)
    assert "Request(p0)" in module
    assert r"/\ pc = [p \in Proc |-> node7]" in module
    assert "CONSTANTS node7, p0" in module
    assert "Enter(p0)" in module
    assert "TraceNotCompleted == monitor # TraceLength" in module
    assert "[][MonitorNext]_MonitorVars" in module


def test_trace_model_values_include_uppercase_upstream_atoms() -> None:
    witness = TraceWitness(
        witness_id="upstream-task",
        kind="positive",
        description="An upstream task atom appears in a projected function.",
        steps=[
            TraceStep(
                action="Acquire",
                arguments=["Task1"],
                pre={"taskStates": "(Task1 :> running @@ Task2 :> running)"},
                post={"taskStates": "(Task1 :> acquired @@ Task2 :> running)"},
            )
        ],
    )

    assert trace_model_values(witness) == ["Task1", "Task2"]
