from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOC = (
    ROOT
    / "docs/calibration/ccf-multi-node-consistency-fable-seed1-pre-api.md"
)
PROMPT = ROOT / "breadth-tasks/ccf-multi-node-consistency/prompt.md"


def test_ccf_fable_pre_api_diagnostic_is_frozen_and_excluded() -> None:
    text = DOC.read_text(encoding="utf-8")
    prose = " ".join(text.split())
    assert "1,394.584 seconds" in text
    assert "four tool calls" in text
    assert "288,598 runtime-metered tokens" in text
    assert "fails the resource gate" in text
    assert "generated `Solution.tla` passed SANY" in text
    assert "bounded semantic sidecar is deliberately excluded" in text
    assert "not evidence that the candidate semantics pass or fail" in prose
    assert "Commit `1a60960`" in text
    assert "fresh Fable run" in prose
    assert "cannot establish the benchmark-wide" in prose

    hashes = {
        "31d0629e74e07b2e9122436c671dc7fa31fbb19e666d1208a7559a75d701dc0f",
        "bce3d5f2c5ecf9f27d3e755c7b61a18da08329b1e2a8bc08b27bb265a96487cf",
        "033ec4ab52c4515de166b9d69737f6ea382d877aa59a7943761865474ddebce8",
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "393dca66da313059bc43451bda1a2cf2d64d402237191e5bdae18d9f1a94621b",
    }
    assert all(digest in text for digest in hashes)


def test_current_ccf_prompt_requires_contract_level_init_and_next() -> None:
    prompt = PROMPT.read_text(encoding="utf-8")
    assert "Candidate semantic entry points: `Init`, `Next`" in prompt
    assert "candidate `Init` must admit the same initial states" in prompt
    assert "candidate `Next` must implement the same transition relation" in prompt
    assert "`MCNextMultiNodeAction`" in prompt
