from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path
from typing import Literal

from .process import ProcessResult
from .semantics import SHIM_CLASSES

GENERATED_RE = re.compile(r"(\d+) states generated")
DISTINCT_RE = re.compile(r"(\d+) distinct states found")
# TLC appends the location of the INSTANCE statement after the module name when
# it reports a definition that an instantiated module supplies, as in
# `<Init line 13, col 1 to line 13, col 4 of module Barrier (20 1 20 16)>: 1:1`.
# The trailing group accepts that suffix, so an instantiated module reports its
# coverage instead of dropping out of the report.
ACTION_COVERAGE_RE = re.compile(
    r"^<([A-Za-z][A-Za-z0-9_]*)\b[^>]*of module "
    r"[A-Za-z][A-Za-z0-9_]*[^>]*>: \d+:(\d+)$",
    re.MULTILINE,
)
# TLC names each coverage line after the definition that it reports. It cannot
# name a sub-action that it reaches through an INSTANCE statement, so it prints
# one line under the reserved label `Action` instead. That label names no
# definition. Recording it as an action count makes an unnamed coverage report
# look like a measured zero for every action that the interface declares.
# A source module that defines its own operator with this name loses its count
# and becomes unreported, which the reader treats as unmeasured, not as failed.
ANONYMOUS_ACTION_LABEL = "Action"


def parse_action_counts(output: str) -> dict[str, int]:
    """Read the per-action coverage counts out of one TLC report.

    TLC reports every leaf action of the next-state relation, and it gives a
    leaf that never fires an explicit zero. A name that this mapping omits is
    therefore a name that TLC did not report, which is not a measured zero.
    """

    return {
        name: int(count)
        for name, count in ACTION_COVERAGE_RE.findall(output)
        if name != ANONYMOUS_ACTION_LABEL
    }


def _last_count(pattern: re.Pattern[str], output: str) -> int | None:
    matches = pattern.findall(output)
    return int(matches[-1]) if matches else None


class ToolchainUnavailable(RuntimeError):
    pass


def sany_succeeded(result: ProcessResult) -> bool:
    """Accept exit-zero SANY runs with warnings, but reject runs with errors."""

    output = result.stdout + "\n" + result.stderr
    failure_markers = (
        "Fatal errors while parsing",
        "*** Errors:",
        "AbortException",
    )
    return (
        result.exit_code == 0
        and not result.timed_out
        and not any(marker in output for marker in failure_markers)
    )


class TlaToolchain:
    def __init__(
        self,
        jar: Path | None = None,
        java: str = "java",
        max_heap_mb: int | None = None,
    ) -> None:
        if max_heap_mb is not None and max_heap_mb < 256:
            raise ValueError("max_heap_mb must be at least 256")
        configured = jar or (Path(os.environ["TLAPLUS_JAR"]) if "TLAPLUS_JAR" in os.environ else None)
        if configured is None:
            local = Path("tools/tla2tools.jar")
            configured = local if local.is_file() else None
        if configured is None or not configured.is_file():
            raise ToolchainUnavailable(
                "TLA+ Tools JAR not found; set TLAPLUS_JAR or run scripts/fetch-tools"
            )
        self.jar = configured.resolve()
        self.java = java
        self.max_heap_mb = max_heap_mb

    def _run(
        self,
        args: list[str],
        cwd: Path,
        timeout: int,
        *,
        classpath: str | None = None,
        options: tuple[str, ...] = (),
    ) -> ProcessResult:
        heap = [f"-Xmx{self.max_heap_mb}m"] if self.max_heap_mb is not None else []
        # SANY unpacks the standard modules from the JAR into the temporary
        # directory, and TLC puts its disk state queue there. The default
        # directory is shared, so two processes that run at the same time read
        # and write the same `Sequences.tla`. A concurrent sweep then fails
        # with a missing standard module or a null parse result. Give each
        # process the work directory instead, which is unique per run.
        command = [
            self.java,
            *heap,
            f"-Djava.io.tmpdir={cwd}",
            *options,
            "-cp",
            classpath or str(self.jar),
            *args,
        ]
        started = time.monotonic()
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(cwd),
            "TMPDIR": str(cwd),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
        }
        try:
            completed = subprocess.run(
                command,
                cwd=cwd,
                env=env,
                text=True,
                capture_output=True,
                timeout=timeout,
                check=False,
            )
            duration = time.monotonic() - started
            combined = completed.stdout + "\n" + completed.stderr
            action_counts = parse_action_counts(combined)
            return ProcessResult(
                command=command,
                exit_code=completed.returncode,
                duration_seconds=duration,
                stdout=completed.stdout,
                stderr=completed.stderr,
                # TLC emits periodic progress lines using the same phrases as
                # its final summary. Use the final count; selecting the first
                # progress sample makes metrics depend on wall-clock timing.
                states_found=_last_count(GENERATED_RE, combined),
                distinct_states=_last_count(DISTINCT_RE, combined),
                action_counts=action_counts,
            )
        except subprocess.TimeoutExpired as exc:
            return ProcessResult(
                command=command,
                exit_code=None,
                timed_out=True,
                duration_seconds=time.monotonic() - started,
                stdout=exc.stdout or "",
                stderr=exc.stderr or "",
            )

    def sany(self, module: str, cwd: Path, timeout: int = 60) -> ProcessResult:
        return self._run(["tla2sany.SANY", module], cwd, timeout)

    def tlc(
        self,
        module: str,
        cwd: Path,
        config: str | None,
        timeout: int,
        workers: int = 1,
        *,
        checker_access: Literal["all", "level", "none"],
        coverage: bool = False,
        simulation_seed: int | None = None,
        simulation_traces: int | None = None,
        simulation_depth: int | None = None,
        check_deadlocks: bool = True,
        dump_graph: str | None = None,
        dump_states: str | None = None,
    ) -> ProcessResult:
        """Run TLC on one module.

        `checker_access` limits what the specification can learn from TLC.
        "all" runs the unchanged TLC. "none" refuses every library operator
        that reads or controls the checker. "level" also permits
        `TLCGet("level")`.
        """

        args = ["tlc2.TLC", "-cleanup", "-workers", str(workers)]
        if not check_deadlocks:
            args.append("-deadlock")
        if coverage:
            args.extend(["-coverage", "1"])
        if dump_graph is not None:
            if (
                not dump_graph
                or Path(dump_graph).name != dump_graph
                or not dump_graph.endswith(".dot")
            ):
                raise ValueError("dump_graph must be a local .dot filename")
            args.extend(["-dump", "dot,actionlabels,snapshot", dump_graph])
        if dump_states is not None:
            if dump_graph is not None:
                raise ValueError("dump_graph and dump_states are exclusive")
            if (
                not dump_states
                or Path(dump_states).name != dump_states
                or not dump_states.endswith(".dump")
            ):
                raise ValueError("dump_states must be a local .dump filename")
            # TLC appends the suffix itself.
            args.extend(["-dump", dump_states.removesuffix(".dump")])
        if config:
            args.extend(["-config", config])
        if simulation_seed is not None:
            args.extend(
                [
                    "-seed",
                    str(simulation_seed),
                    "-depth",
                    str(simulation_depth),
                    "-simulate",
                    f"num={simulation_traces}",
                ]
            )
        args.append(module.removesuffix(".tla"))
        if checker_access == "all":
            return self._run(args, cwd, timeout)
        if not (SHIM_CLASSES / "tlc2/overrides/TLCOverrides.class").is_file():
            raise ToolchainUnavailable(
                "TLC operator overrides not built; run ./scripts/build-sany-shim"
            )
        return self._run(
            args,
            cwd,
            timeout,
            # The manifest of the JAR also loads a `CommunityModules.jar` beside
            # it, which can have its own `TLCOverrides`. Put ours first.
            classpath=os.pathsep.join([str(SHIM_CLASSES), str(self.jar)]),
            options=(
                f"-Dtla.toolkit.level={str(checker_access == 'level').lower()}",
            ),
        )
