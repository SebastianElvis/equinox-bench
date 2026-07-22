from tla_agent_bench.models import TaskSpec
from tla_agent_bench.traces import (
    TraceStep,
    TraceWitness,
    generate_positive_trace_monitor,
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
