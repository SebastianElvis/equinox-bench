from __future__ import annotations

import re
from pathlib import Path

import pytest

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.tla.behavior import load_behavior_contract


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "dataset/tasks"


def _section(prompt: str, heading: str, next_heading: str) -> str:
    return prompt.split(heading, 1)[1].split(next_heading, 1)[0]


@pytest.mark.parametrize(
    ("task_id", "source_operators"),
    [
        ("ccf-multi-node-consistency", ("`Init`", "`MCNextMultiNodeAction`")),
        ("asyncio-lock-canceled-waiter-bug", ("`Init`", "`Next`")),
        ("asyncio-lock-canceled-waiter-fix", ("`Init`", "`Next`")),
        ("aiorwlock-current-production", ("`LockInit`", "`Next`")),
        ("voucher-transaction-lifecycle", ("`VInit`", "`VNext`")),
        ("poison-pill-blocking-queue", ("`Init`", "`Next`")),
        ("two-phase-commit-protocol", ("`TPInit`", "`TPNext`")),
    ],
)
def test_configured_prompt_exposes_the_candidate_behavior_api(
    task_id: str,
    source_operators: tuple[str, str],
) -> None:
    package = TASKS / task_id
    task, validation = validate_intake_task(package / "hidden-eval-data/manifest.yaml")
    contract = load_behavior_contract(package)
    prompt = (package / task.prompt_path).read_text(encoding="utf-8")
    transitions = _section(prompt, "## Transitions", "## Faults")
    observable = _section(prompt, "## Observable Interface", "## Deliverables")

    assert validation["prompt_verified"] is True
    assert contract.init_operator == "Init"
    assert contract.next_operator == "Next"
    assert "`Init`" in observable
    assert "`Next`" in observable
    assert "candidate `Init`" in transitions
    assert "candidate `Next`" in transitions
    for source_operator in source_operators:
        if contract.source_variables and source_operator not in {"`Init`", "`Next`"}:
            assert source_operator not in prompt
        else:
            assert source_operator in transitions


@pytest.mark.parametrize(
    "task_id",
    [
        "poison-apple-blocking-queue",
        "dfinity-file-based-lease",
        "pingcap-raft-merge",
        "raft-and-fsync",
        "pull-raft-variant-2",
        "standard-raft",
    ],
)
def test_direct_prompt_names_the_source_and_candidate_steps(task_id: str) -> None:
    package = TASKS / task_id
    task, validation = validate_intake_task(package / "hidden-eval-data/manifest.yaml")
    prompt = (package / task.prompt_path).read_text(encoding="utf-8")
    transitions = " ".join(
        _section(prompt, "## Transitions", "## Faults").split()
    )

    assert validation["prompt_verified"] is True
    assert "candidate `Init`" in transitions
    assert "candidate `Next`" in transitions
    assert "source `Init`" in transitions
    assert "source `Next`" in transitions


@pytest.mark.parametrize(
    "task_id",
    [
        "kraft-pull-raft",
        "raft-reconfiguration-add-remove",
        "kafka-consumer-group-kip-848",
        "dfinity-sns-swap",
        "raft-reconfiguration-joint-consensus",
        "kafka-replication-kraft-v3-5",
    ],
)
def test_source_exact_prompt_matches_the_source_steps(task_id: str) -> None:
    package = TASKS / task_id
    task, validation = validate_intake_task(package / "hidden-eval-data/manifest.yaml")
    prompt = (package / task.prompt_path).read_text(encoding="utf-8")
    transitions = _section(prompt, "## Transitions", "## Faults")
    observable = _section(prompt, "## Observable Interface", "## Deliverables")
    source = (package / "upstream" / task.source_record.root).read_text(
        encoding="utf-8"
    )

    assert validation["prompt_verified"] is True
    assert "candidate `Init`" in transitions
    assert "candidate `Next`" in transitions
    assert "source `Init`" in transitions
    assert "source `Next`" in transitions
    assert re.search(r"\bInit\b", observable)
    assert re.search(r"\bNext\b", observable)
    assert re.search(r"^Init\s*==", source, re.MULTILINE)
    assert re.search(r"^Next\s*==", source, re.MULTILINE)
