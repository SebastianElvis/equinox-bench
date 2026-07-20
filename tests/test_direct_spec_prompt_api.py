from __future__ import annotations

from pathlib import Path

from tla_agent_bench.breadth import validate_breadth_task


ROOT = Path(__file__).resolve().parents[1]
TASK_IDS = (
    "poison-apple-blocking-queue",
    "dfinity-file-based-lease",
    "pingcap-raft-merge",
    "raft-and-fsync",
    "pull-raft-variant-2",
    "standard-raft",
)


def _section(prompt: str, heading: str, next_heading: str) -> str:
    return prompt.split(heading, 1)[1].split(next_heading, 1)[0]


def test_direct_spec_prompts_require_candidate_init_and_next() -> None:
    for task_id in TASK_IDS:
        package = ROOT / "breadth-tasks" / task_id
        task, validation = validate_breadth_task(package / "breadth-task.yaml")
        prompt = (package / task.prompt_path).read_text(encoding="utf-8")
        transitions = _section(prompt, "## Transitions", "## Faults")
        observable = _section(
            prompt, "## Observable Interface", "## Deliverables"
        )
        normalized_transitions = " ".join(transitions.split())
        normalized_observable = " ".join(observable.split())

        assert validation["prompt_verified"] is True
        assert "candidate `Init`" in normalized_transitions
        assert "candidate `Next`" in normalized_transitions
        assert "source `Init`" in normalized_transitions
        assert "source `Next`" in normalized_transitions
        assert "candidate semantic entry points" in normalized_observable.lower()
        assert "`Init`, `Next`" in normalized_observable
