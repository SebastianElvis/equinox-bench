import os
from pathlib import Path

import pytest

from tla_agent_bench.scoring import score_task
from tla_agent_bench.toolchain import TlaToolchain

ROOT = Path(__file__).resolve().parents[1]


def _toolchain() -> TlaToolchain:
    configured = os.environ.get("TLAPLUS_JAR")
    jar = Path(configured) if configured else ROOT / "tools/tla2tools.jar"
    if not jar.is_file():
        pytest.skip("run scripts/fetch-tools to enable TLC integration tests")
    return TlaToolchain(jar)


def test_golden_submission_passes_every_gate() -> None:
    result = score_task(
        ROOT / "tasks/dev/token-ring-mutex",
        ROOT / "examples/submissions/token-ring-mutex/golden",
        _toolchain(),
    )
    assert result.passed
    assert len(result.gates) == 10
    assert all(gate.passed for gate in result.gates)


def test_stutter_only_submission_is_rejected() -> None:
    result = score_task(
        ROOT / "tasks/dev/token-ring-mutex",
        ROOT / "examples/submissions/token-ring-mutex/stutter-only",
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
            ROOT / "tasks/dev/worker-cycle",
            ROOT / f"examples/submissions/worker-cycle/{mode}",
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
