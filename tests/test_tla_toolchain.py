from pathlib import Path

import pytest

from tla_agent_bench.models import ProcessResult
from tla_toolkit.toolchain import (
    DISTINCT_RE,
    GENERATED_RE,
    TlaToolchain,
    ToolchainUnavailable,
    _last_count,
)

ROOT = Path(__file__).resolve().parents[1]
REFUSED = "Refused checker-dependent operator"


def test_tlc_state_parser_uses_final_summary_not_progress_sample() -> None:
    output = """
Progress(17): 1000 states generated, 200 distinct states found
Progress(18): 2000 states generated, 300 distinct states found
7258576 states generated, 1358763 distinct states found, 0 states left on queue.
"""
    assert _last_count(GENERATED_RE, output) == 7_258_576
    assert _last_count(DISTINCT_RE, output) == 1_358_763


def test_tlc_state_parser_allows_missing_counts() -> None:
    assert _last_count(GENERATED_RE, "SANY output only") is None
    assert _last_count(DISTINCT_RE, "SANY output only") is None


def test_toolchain_adds_requested_java_heap(tmp_path: Path) -> None:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test")
    toolchain = TlaToolchain(jar, max_heap_mb=16 * 1024)

    assert toolchain.max_heap_mb == 16 * 1024


def test_toolchain_rejects_tiny_java_heap(tmp_path: Path) -> None:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test")

    with pytest.raises(ValueError, match="at least 256"):
        TlaToolchain(jar, max_heap_mb=128)


def test_tlc_adds_deadlock_flag_only_when_check_is_disabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test")
    toolchain = TlaToolchain(jar)
    calls: list[list[str]] = []

    def fake_run(args: list[str], cwd: Path, timeout: int) -> ProcessResult:
        calls.append(args)
        return ProcessResult(command=args, exit_code=0, duration_seconds=0.0)

    monkeypatch.setattr(toolchain, "_run", fake_run)

    toolchain.tlc(
        "Protocol.tla", tmp_path, "Protocol.cfg", 10, checker_access="all"
    )
    toolchain.tlc(
        "Protocol.tla",
        tmp_path,
        "Protocol.cfg",
        10,
        checker_access="all",
        check_deadlocks=False,
    )

    assert "-deadlock" not in calls[0]
    assert "-deadlock" in calls[1]


def _run_tlc(
    tmp_path: Path, definitions: str, *, checker_access: str, config: str = ""
) -> ProcessResult:
    (tmp_path / "Probe.tla").write_text(
        "---- MODULE Probe ----\n"
        "EXTENDS Naturals, Sequences, TLC, Randomization\n"
        f"VARIABLE x\nInit == x = 0\n{definitions}\n====\n",
        encoding="utf-8",
    )
    (tmp_path / "Probe.cfg").write_text(
        f"INIT Init\nNEXT Next\n{config}", encoding="utf-8"
    )
    try:
        return TlaToolchain(ROOT / "tools/tla2tools.jar").tlc(
            "Probe.tla",
            tmp_path,
            "Probe.cfg",
            60,
            check_deadlocks=False,
            checker_access=checker_access,
        )
    except ToolchainUnavailable as error:
        pytest.skip(str(error))


@pytest.mark.parametrize(
    ("operator", "checker_access"),
    (
        ("RandomElement({0}) = 0", "none"),
        ("RandomSubset(1, {0}) = {0}", "none"),
        ("RandomSetOfSubsets(1, 1, {0}) /= {}", "none"),
        ("TestRandomSetOfSubsets(1, 1, {0}) /= <<>>", "none"),
        ("JavaTime > 0", "none"),
        ('TLCSet("exit", TRUE)', "none"),
        ("TLCSet(1, 0) /\\ TLCGet(1) = 0", "none"),
        ('TLCGet("level") > 0', "none"),
        ('TLCGet("distinct") > 0', "level"),
    ),
)
def test_tlc_refuses_an_operator_that_depends_on_the_checker(
    tmp_path: Path, operator: str, checker_access: str
) -> None:
    result = _run_tlc(
        tmp_path, f"Next == {operator} /\\ x' = x", checker_access=checker_access
    )

    assert result.exit_code not in {0, None}
    assert REFUSED in result.stdout + result.stderr
    # The JAR also loads a `CommunityModules.jar` beside it, which can have its
    # own overrides, so the classes of this project must come first.
    classpath = result.command[result.command.index("-cp") + 1]
    assert not classpath.startswith(str(ROOT / "tools/tla2tools.jar"))


def test_a_restricted_run_needs_the_compiled_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Java ignores a missing class path entry, so TLC would run unrestricted."""

    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test")
    monkeypatch.setattr("tla_toolkit.toolchain.SHIM_CLASSES", tmp_path / "absent")

    with pytest.raises(ToolchainUnavailable, match="build-sany-shim"):
        TlaToolchain(jar).tlc("Probe.tla", tmp_path, None, 10, checker_access="none")


def test_a_configuration_override_cannot_avoid_the_refusal(tmp_path: Path) -> None:
    result = _run_tlc(
        tmp_path,
        "Pick(s) == 0\nNext == x' = Pick({0})",
        checker_access="none",
        config="CONSTANT Pick <- RandomElement\n",
    )

    assert REFUSED in result.stdout + result.stderr


def test_tlc_accepts_a_use_that_cannot_change_a_value(tmp_path: Path) -> None:
    """An unused definition, a numbered register, a message, and a level bound."""

    result = _run_tlc(
        tmp_path,
        """ASSUME TLCSet(1, 0)
Clock == JavaTime
Draw == RandomElement({0, 1})
Bound == TLCGet("level") < 50
Next == Assert(x = 0, "bad x " \\o ToString(x)) /\\ x' = x""",
        checker_access="level",
        config="INVARIANT Bound\n",
    )

    assert result.exit_code == 0, result.stdout


def test_equal_values_print_as_equal_text(tmp_path: Path) -> None:
    equalities = """/\\ ToString((1 :> 5) @@ (2 :> 6)) = ToString((2 :> 6) @@ (1 :> 5))
  /\\ ToString(<<5, 6>>) = ToString([i \\in 1..2 |-> i + 4])
  /\\ ToString([a |-> 1, b |-> 2]) = ToString([b |-> 2, a |-> 1])
  /\\ ToString([a |-> 1]) = ToString("a" :> 1)
  /\\ ToString({1, 2, 3}) = ToString(1..3)
  /\\ ToString({1, 2 - 1}) = ToString({1})
  /\\ ToString({<<1, {2, 3}>>}) = ToString({<<1, {3, 2}>>})
  /\\ ToString(<<>>) = ToString([i \\in {} |-> i])
  /\\ ToString({"b", "a"}) = ToString({"a", "b"})
  /\\ ToString(7) = "7" /\\ ToString("a") /= ToString("b")"""
    definitions = f"ASSUME\n  {equalities}\nNext == x' = x"

    assert _run_tlc(tmp_path, definitions, checker_access="none").exit_code == 0
    # The unchanged TLC prints the form that it stores.
    assert _run_tlc(tmp_path, definitions, checker_access="all").exit_code != 0
