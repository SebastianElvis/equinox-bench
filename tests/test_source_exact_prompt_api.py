from __future__ import annotations

import re
from pathlib import Path

from tla_agent_bench.intake import validate_intake_task


ROOT = Path(__file__).resolve().parents[1]
TASK_IDS = {
    "kraft-pull-raft",
    "raft-reconfiguration-add-remove",
    "kafka-consumer-group-kip-848",
    "dfinity-sns-swap",
    "raft-reconfiguration-joint-consensus",
    "kafka-replication-kraft-v3-5",
}


def _section(prompt: str, heading: str, next_heading: str) -> str:
    return prompt.split(heading, 1)[1].split(next_heading, 1)[0]


def test_source_exact_prompts_require_candidate_init_and_next() -> None:
    for task_id in TASK_IDS:
        package = ROOT / "dataset" / "tasks" / task_id
        task, validation = validate_intake_task(package / "hidden-eval-data/manifest.yaml")
        prompt = (package / task.prompt_path).read_text(encoding="utf-8")
        transitions = _section(prompt, "## Transitions", "## Faults")
        observable = _section(
            prompt, "## Observable Interface", "## Deliverables"
        )
        source = (package / "upstream" / task.source_record.root).read_text(
            encoding="utf-8"
        )

        assert validation["prompt_verified"] is True
        assert "candidate `Init`" in transitions
        assert "candidate `Next`" in transitions
        assert "source `Init`" not in transitions
        assert "source `Next`" not in transitions
        assert re.search(r"\bInit\b", observable)
        assert re.search(r"\bNext\b", observable)
        assert re.search(r"^Init\s*==", source, re.MULTILINE)
        assert re.search(r"^Next\s*==", source, re.MULTILINE)
