from __future__ import annotations

from pathlib import Path

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.task_semantic import ObservableSemanticContract
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SOURCE_OPERATORS = {
    "ccf-multi-node-consistency": ("`Init`", "`MCNextMultiNodeAction`"),
    "asyncio-lock-canceled-waiter-bug": ("`Init`", "`Next`"),
    "asyncio-lock-canceled-waiter-fix": ("`Init`", "`Next`"),
    "aiorwlock-current-production": ("`LockInit`", "`Next`"),
    "voucher-transaction-lifecycle": ("`VInit`", "`VNext`"),
    "poison-pill-blocking-queue": ("`Init`", "`Next`"),
    "two-phase-commit-protocol": ("`TPInit`", "`TPNext`"),
}


def _section(prompt: str, heading: str, next_heading: str) -> str:
    return prompt.split(heading, 1)[1].split(next_heading, 1)[0]


def test_configured_spec_prompts_require_the_candidate_semantic_api() -> None:
    for task_id, source_operators in EXPECTED_SOURCE_OPERATORS.items():
        package = ROOT / "dataset" / "tasks" / task_id
        task, validation = validate_intake_task(package / "task.yaml")
        contract = load_model(
            package / "analysis/semantic-validation/contract.yaml", ObservableSemanticContract
        )
        prompt = (package / task.prompt_path).read_text(encoding="utf-8")
        transitions = _section(prompt, "## Transitions", "## Faults")
        observable = _section(
            prompt, "## Observable Interface", "## Deliverables"
        )

        assert validation["prompt_verified"] is True
        assert contract.init_operator == "Init"
        assert contract.next_operator == "Next"
        assert "`Init`" in observable
        assert "`Next`" in observable
        assert "candidate `Init`" in transitions
        assert "candidate `Next`" in transitions
        assert source_operators[0] in transitions
        assert source_operators[1] in transitions
