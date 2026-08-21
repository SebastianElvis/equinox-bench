from __future__ import annotations

from pathlib import Path

import pytest

from data_analysis.families import protocol_families

MODELS = (
    "claude-opus-5",
    "claude-sonnet-5",
    "gpt-5.6-sol",
    "gpt-5.6-terra",
)


def _rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for family, task, passing in (
        ("memory_reclamation", "task-a", ()),
        ("consensus_smr", "task-b", ("claude-opus-5",)),
        ("consensus_smr", "task-c", MODELS),
    ):
        rows.extend(
            {
                "category": family,
            "task": task,
            "model": model,
            "seed": 1,
            "official_pass": model in passing,
            }
            for model in MODELS
        )
    return rows


def test_protocol_families_reports_one_rate_for_each_configuration() -> None:
    families = protocol_families(_rows(), MODELS)

    # A rising order puts the family that passes nothing first.
    assert [family.label for family in families] == [
        "Memory reclamation",
        "Consensus and SMR",
    ]
    assert families[0].tasks == 1
    assert families[0].rate_percent == 0.0
    assert families[1].tasks == 2
    assert families[1].model_rate_percent("claude-opus-5") == 100.0
    assert families[1].model_rate_percent("gpt-5.6-terra") == 50.0
    assert families[1].rate_percent == pytest.approx(62.5)


def test_protocol_families_reports_pass_at_three_instead_of_attempt_rate() -> None:
    rows = [
        {
            "category": "consensus_smr",
            "task": "task-a",
            "model": model,
            "seed": seed,
            "official_pass": model == "claude-opus-5" and seed == 3,
        }
        for model in MODELS
        for seed in (1, 2, 3)
    ]

    family = protocol_families(rows, MODELS)[0]

    assert family.attempts_per_group == 3
    assert family.attempts == 12
    assert family.groups == 4
    assert family.solved_groups == 1
    assert family.model_rate_percent("claude-opus-5") == 100.0
    assert family.rate_percent == 25.0


def test_protocol_families_excludes_an_incomplete_group() -> None:
    rows = [
        {
            "category": "consensus_smr",
            "task": "task-a",
            "model": model,
            "seed": seed,
            "eligible_for_official_score": not (
                model == "claude-opus-5" and seed == 1
            ),
            "official_pass": seed == 3,
        }
        for model in MODELS
        for seed in (1, 2, 3)
    ]

    family = protocol_families(rows, MODELS)[0]

    assert family.groups == 3
    assert family.attempts == 9
    assert family.solved_groups == 3


def test_protocol_families_rejects_an_unknown_family() -> None:
    rows = _rows()
    rows[0]["category"] = "not-a-family"

    with pytest.raises(ValueError, match="unexpected protocol family"):
        protocol_families(rows, MODELS)


def test_protocol_families_rejects_an_unknown_model() -> None:
    rows = _rows()
    rows[0]["model"] = "not-a-model"

    with pytest.raises(ValueError, match="unexpected model"):
        protocol_families(rows, MODELS)


def test_protocol_families_rejects_a_repeated_seed() -> None:
    rows = _rows()
    rows.append(dict(rows[0]))

    with pytest.raises(ValueError, match="repeats a run seed"):
        protocol_families(rows, MODELS)


def test_render_families_writes_a_pdf(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    from data_analysis.figures import AGENT_STYLES, render_families

    output = tmp_path / "protocol-families.pdf"

    render_families(protocol_families(_rows(), tuple(AGENT_STYLES)), output)

    assert output.read_bytes().startswith(b"%PDF")
