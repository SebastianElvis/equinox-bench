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


def test_render_families_writes_a_pdf(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    from data_analysis.figures import AGENT_STYLES, render_families

    output = tmp_path / "protocol-families.pdf"

    render_families(protocol_families(_rows(), tuple(AGENT_STYLES)), output)

    assert output.read_bytes().startswith(b"%PDF")
