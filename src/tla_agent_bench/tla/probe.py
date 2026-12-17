from __future__ import annotations

import hashlib
import shutil
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Literal, Protocol

import yaml

from ..intake import PROMPT_READY_STATUSES, validate_intake_task
from ..io import resolve_inside
from ..models import InterfaceRecord, ProcessResult, TaskSpec, SourceFileRole
from ..task_package import SOURCE_ADAPTER, TASK_INTERFACE, package_root_from_manifest
from .modules import config_entry_module, stage1_input_digests
from tla_toolkit.signatures import parse_signature, parse_module_interface
from tla_toolkit.toolchain import TlaToolchain, sany_succeeded


TLAPLUS_TOOLS_VERSION = "1.7.4"
TLAPLUS_TOOLS_SHA256 = (
    "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
)
DEFAULT_TIMEOUT_SECONDS = 120
MAX_TIMEOUT_SECONDS = 600
MAX_SOURCE_TIMEOUT_SECONDS = 1_800
MAX_SOURCE_WORKERS = 16
# One TLC process at a time holds this heap, because a curator record runs the
# checks in series. Raise this only with the memory that one process can hold
# alone. Two concurrent processes at this size would swap.
MAX_HEAP_GB = 64
MAX_CANDIDATE_FILES = 100
MAX_CANDIDATE_BYTES = 10 * 1024 * 1024
OUTPUT_TAIL_CHARS = 4_000
RECEIPT_PROCESS_FIELDS = (
    "entry_module",
    "config",
    "passed",
    "exit_code",
    "violation",
    "states_found",
    "distinct_states",
    "action_counts",
    "reason",
)


class _Toolchain(Protocol):
    jar: Path

    def sany(self, module: str, cwd: Path, timeout: int = 60) -> ProcessResult: ...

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
    ) -> ProcessResult: ...


def _validate_timeout(timeout_seconds: int) -> None:
    if not 1 <= timeout_seconds <= MAX_TIMEOUT_SECONDS:
        raise ValueError(
            f"timeout_seconds must be between 1 and {MAX_TIMEOUT_SECONDS}"
        )


def _validate_source_limits(timeout_seconds: int, workers: int) -> None:
    if not 1 <= timeout_seconds <= MAX_SOURCE_TIMEOUT_SECONDS:
        raise ValueError(
            "source timeout_seconds must be between 1 and "
            f"{MAX_SOURCE_TIMEOUT_SECONDS}"
        )
    if not 1 <= workers <= MAX_SOURCE_WORKERS:
        raise ValueError(
            f"source workers must be between 1 and {MAX_SOURCE_WORKERS}"
        )


def _jar_attestation(toolchain: _Toolchain) -> dict[str, Any]:
    jar = Path(toolchain.jar)
    if not jar.is_file():
        raise ValueError(f"TLA+ Tools JAR does not exist: {jar}")
    digest = hashlib.sha256(jar.read_bytes()).hexdigest()
    if digest != TLAPLUS_TOOLS_SHA256:
        raise ValueError(
            "task diagnostics require pinned TLA+ Tools "
            f"{TLAPLUS_TOOLS_VERSION}: expected SHA-256 "
            f"{TLAPLUS_TOOLS_SHA256}, got {digest}"
        )
    return {
        "version": TLAPLUS_TOOLS_VERSION,
        "sha256": digest,
        "pinned": True,
    }


def _tail(value: str) -> str:
    if len(value) <= OUTPUT_TAIL_CHARS:
        return value
    return value[-OUTPUT_TAIL_CHARS:]


def _hide_host_paths(value: str, work: Path) -> str:
    """Hide the host directories that SANY and TLC print, keep the file names."""

    # The work directory sits inside the temporary directory, so replace it
    # first. macOS resolves the temporary directory under `/private`. SANY
    # also prints the JAR path when it resolves a standard module, so hide
    # the home directory that holds the checkout and the toolchain.
    for path, name in (
        (work, "<work>"),
        (Path(tempfile.gettempdir()), "<temp>"),
        (Path.home(), "<home>"),
    ):
        for host in (str(path.resolve()), str(path)):
            value = value.replace(host, name)
    return value


def _process_summary(
    result: ProcessResult, *, passed: bool, work: Path
) -> dict[str, Any]:
    return {
        "passed": passed,
        "violation": _tlc_violation(result),
        "exhaustive": _tlc_search_was_exhaustive(result),
        "exit_code": result.exit_code,
        "timed_out": result.timed_out,
        "duration_seconds": result.duration_seconds,
        "states_found": result.states_found,
        "distinct_states": result.distinct_states,
        "action_counts": result.action_counts,
        "stdout_tail": _hide_host_paths(_tail(result.stdout), work),
        "stderr_tail": _hide_host_paths(_tail(result.stderr), work),
    }


def source_execution_receipt(result: dict[str, Any]) -> dict[str, Any]:
    """Return the compact record that the dataset commits."""

    def process(raw: dict[str, Any]) -> dict[str, Any]:
        return {
            name: value
            for name in RECEIPT_PROCESS_FIELDS
            if (value := raw.get(name)) is not None and value != {}
        }

    api = result["required_api"].get("passed")
    reachability = result["required_action_reachability"]
    action = reachability.get("passed")
    if reachability.get("reason") == "observable_interface_missing":
        interface_result = "unmeasured"
    elif api is False or action is False:
        interface_result = "failed"
    else:
        interface_result = "passed"
    return {
        "inputs": result["inputs"],
        "toolchain_sha256": result["toolchain"]["sha256"],
        "limits": {
            name: result["limits"][name]
            for name in (
                "max_heap_mb",
                "tlc_timeout_seconds_per_config",
                "workers",
            )
        },
        "parsing": [process(item) for item in result["sany_entries"]],
        "executions": [process(item) for item in result["tlc"]],
        "interface_result": interface_result,
    }


#: TLC reports what it found through its exit code. These codes mean that TLC
#: ran the model and reached a definite answer about it: a deadlock, a violated
#: invariant, a violated temporal property, a failed assumption, or a failed
#: assertion. The pinned source executed inside the budget in every one of these
#: cases, which is what a bounded execution states.
#:
#: The dataset holds sources that demonstrate a defect on purpose, so a violated
#: property is often the reason a curator imported the source. Reading a
#: non-zero exit as "the source did not run" rejects those sources for doing
#: what they were imported to do.
TLC_VIOLATION_CODES = {
    10: "assumption",
    11: "deadlock",
    12: "safety",
    13: "liveness",
    14: "assertion",
}


def _tlc_violation(result: ProcessResult) -> str | None:
    """Name the finding that stopped TLC, or None when it found none."""

    if result.timed_out:
        return None
    return TLC_VIOLATION_CODES.get(result.exit_code or 0)


def _tlc_succeeded(result: ProcessResult) -> bool:
    """Report whether TLC ran the model, not whether the model behaved.

    A violated property is a result about the source, not a failure to execute.
    A crash, a timeout, and an evaluation failure remain failures.
    """

    if result.timed_out:
        return False
    return result.exit_code == 0 or _tlc_violation(result) is not None


def _tlc_search_was_exhaustive(result: ProcessResult) -> bool:
    """Report whether TLC explored the whole model at this finite scope.

    TLC stops at the first state that violates a safety property or deadlocks,
    so the search covers part of the model. An action that no partial search
    reached may still be reachable, and no reader may call it unreachable.
    """

    return _tlc_succeeded(result) and _tlc_violation(result) is None


def _copy_flat(
    files: list[tuple[Path, str]],
    destination: Path,
) -> dict[str, str]:
    """Copy TLA modules by module filename, rejecting ambiguous collisions."""

    copied: dict[str, str] = {}
    for source, relative in files:
        name = PurePosixPath(relative).name
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        previous = copied.get(name)
        if previous is not None:
            if previous != digest:
                raise ValueError(
                    f"ambiguous module filename {name!r} has different contents"
                )
            continue
        shutil.copyfile(source, destination / name)
        copied[name] = digest
    return copied


def _required_api_diagnostic(
    task: TaskSpec,
    package_root: Path,
    module_files: list[tuple[Path, str]],
) -> dict[str, Any]:
    # This check reads the pinned source modules, so it needs an interface
    # whose names the source defines. Only `interface.yaml` carries those names.
    interface_path = package_root / TASK_INTERFACE
    if not interface_path.is_file():
        return {
            "available": False,
            "passed": None,
            "reason": "observable_interface_missing",
        }
    interface_record = InterfaceRecord.model_validate(
        yaml.safe_load(interface_path.read_text(encoding="utf-8"))
    )
    interface = interface_record
    contract_path = (
        package_root / SOURCE_ADAPTER
    )
    aliases: dict[str, dict[str, str]] = {
        "source_variables": {},
        "source_actions": {},
        "source_operators": {},
    }
    behavior_operators: dict[str, str] = {}
    if contract_path.is_file():
        raw_contract = yaml.safe_load(
            contract_path.read_text(encoding="utf-8")
        )
        if not isinstance(raw_contract, dict):
            raise ValueError("behavior contract must be a mapping")
        for field in aliases:
            raw_aliases = raw_contract.get(field, {})
            if not isinstance(raw_aliases, dict) or any(
                not isinstance(source, str) or not isinstance(public, str)
                for source, public in raw_aliases.items()
            ):
                raise ValueError(f"{field} must map source names to public names")
            aliases[field] = raw_aliases
        # A contract renames the initial and next-state operators through a
        # dedicated path, not through `source_operators`. Read that path here.
        # Otherwise this check looks for the public name in the source, and a
        # source that calls its initial predicate something else reports a
        # missing operator that the contract already resolved.
        for public_field, path_field, default in (
            ("init_operator", "source_init_operator_path", "Init"),
            ("next_operator", "source_next_operator_path", "Next"),
        ):
            public_name = raw_contract.get(public_field, default)
            path = raw_contract.get(path_field)
            if not isinstance(public_name, str) or not isinstance(path, list):
                continue
            if not path or any(not isinstance(part, str) for part in path):
                raise ValueError(f"{path_field} must hold source names")
            behavior_operators[public_name] = path[-1]

    def source_name(field: str, public_name: str) -> str:
        if field == "source_operators" and public_name in behavior_operators:
            return behavior_operators[public_name]
        matches = [
            source
            for source, public in aliases[field].items()
            if public == public_name
        ]
        if len(matches) > 1:
            raise ValueError(f"ambiguous private alias for {public_name}")
        return matches[0] if matches else public_name

    required_constants = set(interface.constants)
    required_variables = {
        source_name("source_variables", name) for name in interface.variables
    }
    required_actions = {
        (source_name("source_actions", name), arity)
        for name, arity in map(parse_signature, interface.actions)
    }
    required_operators = {
        (source_name("source_operators", name), arity)
        for name, arity in map(parse_signature, interface.operators)
    }

    observed_constants: set[str] = set()
    observed_variables: set[str] = set()
    observed_operators: set[tuple[str, int]] = set()
    unsupported: list[dict[str, Any]] = []
    for path, relative in module_files:
        module_interface = parse_module_interface(path.read_bytes())
        issues = module_interface["issues"]
        if issues and issues != ["duplicate_declaration"]:
            unsupported.append({"file": relative, "issues": issues})
            continue
        observed_constants.update(module_interface["constants"])
        observed_variables.update(module_interface["variables"])
        observed_operators.update(module_interface["operators"])

    missing = {
        "constants": sorted(required_constants - observed_constants),
        "variables": sorted(required_variables - observed_variables),
        "actions": sorted(
            f"{name}/{arity}" for name, arity in required_actions - observed_operators
        ),
        "operators": sorted(
            f"{name}/{arity}" for name, arity in required_operators - observed_operators
        ),
    }
    passed = not unsupported and not any(missing.values())
    return {
        "available": True,
        "passed": passed,
        "reason": None,
        "required_actions": sorted(name for name, _ in required_actions),
        "required_counts": {
            "constants": len(required_constants),
            "variables": len(required_variables),
            "actions": len(required_actions),
            "operators": len(required_operators),
        },
        "missing": missing,
        "unsupported_modules": unsupported,
        "scope": "provided TLA+ module set",
        "limitations": (
            "This checks required names and arities only. It does not prove "
            "reachability, types, or behavior."
        ),
    }


def _required_action_reachability(
    required_api: dict[str, Any],
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Check declared action reachability from existing TLC coverage counts.

    TLC reports a coverage line for every leaf action of the next-state
    relation, and it gives a leaf that never fires an explicit zero. It reports
    no line for a definition that is not a leaf, such as an operator that only
    disjoins other actions or a helper that another action conjoins. So a
    declared action that TLC reports with a zero count is unreachable at this
    finite configuration, and a declared action that TLC never reports is
    unmeasured. This reader keeps the two apart: the first fails the check and
    the second leaves it undecided.
    """

    if required_api.get("available") is not True:
        return {
            "available": False,
            "passed": None,
            "reason": "observable_interface_missing",
            "required_actions": [],
            "observed_counts": {},
            "missing_actions": [],
            "unreported_actions": [],
        }
    required = required_api.get("required_actions")
    if not isinstance(required, list) or any(
        not isinstance(name, str) for name in required
    ):
        raise ValueError("required API lacks normalized action names")
    if required_api.get("passed") is not True:
        return {
            "available": True,
            "passed": None,
            "reason": "required_api_failed",
            "required_actions": required,
            "observed_counts": {},
            "missing_actions": required,
            "unreported_actions": [],
        }
    if not required:
        return {
            "available": True,
            "passed": None,
            "reason": "no_required_actions_declared",
            "required_actions": [],
            "observed_counts": {},
            "missing_actions": [],
            "unreported_actions": [],
        }
    successful_runs = [run for run in runs if run.get("passed") is True]
    if not successful_runs:
        return {
            "available": True,
            "passed": None,
            "reason": "no_successful_tlc_run",
            "required_actions": required,
            "observed_counts": {name: 0 for name in required},
            "missing_actions": required,
            "unreported_actions": [],
        }
    # A partial search proves nothing about an action it never reached, so a
    # zero count from such a run is unmeasured, not unreachable.
    exhaustive_runs = [run for run in successful_runs if run.get("exhaustive")]
    observed = {name: 0 for name in required}
    reported: set[str] = set()
    for run in exhaustive_runs:
        counts = run.get("action_counts", {})
        if not isinstance(counts, dict):
            raise ValueError("TLC action counts must be a mapping")
        for name in required:
            if name not in counts:
                continue
            count = counts[name]
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError("TLC action counts must be nonnegative integers")
            reported.add(name)
            observed[name] += count
    missing = sorted(name for name in reported if observed[name] == 0)
    unreported = sorted(name for name in required if name not in reported)
    if not exhaustive_runs:
        return {
            "available": True,
            "passed": None,
            "reason": "no_exhaustive_tlc_run",
            "required_actions": required,
            "observed_counts": observed,
            "missing_actions": [],
            "unreported_actions": required,
        }
    if missing:
        passed: bool | None = False
        reason: str | None = "required_actions_not_observed"
    elif unreported:
        # TLC ran, but it reported no coverage line for these names. The check
        # measured nothing about them, so it must not report a defect.
        passed, reason = None, "required_actions_not_reported"
    else:
        passed, reason = True, None
    return {
        "available": True,
        "passed": passed,
        "reason": reason,
        "required_actions": required,
        "observed_counts": observed,
        "missing_actions": missing,
        "unreported_actions": unreported,
    }


def _imported_module_files(
    task: TaskSpec, package_root: Path
) -> list[tuple[Path, str]]:
    module_roles = {
        SourceFileRole.ROOT,
        SourceFileRole.DEPENDENCY,
        SourceFileRole.EXTERNAL_DEPENDENCY,
    }
    return [
        (
            resolve_inside(package_root, item.local_path, label="local module"),
            item.source_path,
        )
        for item in task.local_files
        if task.source_file_role(item) in module_roles
        and item.local_path.endswith(".tla")
    ]


def _local_file_for_source(
    task: TaskSpec, package_root: Path, source_path: str
) -> Path:
    matches = [
        item.local_path
        for item in task.local_files
        if item.source_id == "primary"
        if item.source_path == source_path
    ]
    if len(matches) != 1:
        raise ValueError(
            f"expected exactly one imported file for {source_path!r}"
        )
    return resolve_inside(package_root, matches[0], label="local imported file")


def _curator_model_files(
    task: TaskSpec, package_root: Path
) -> list[tuple[Path, str, str]]:
    """Resolve and hash-verify every curator-written model file.

    A curator model file changes what the bounded execution runs, so it carries
    the same hash discipline as an imported file. A missing or edited file is an
    error, not a file the reader skips.
    """

    resolved: list[tuple[Path, str, str]] = []
    for item in task.curator_model:
        path = resolve_inside(
            package_root, item.local_path, label="curator model file"
        )
        if not path.is_file():
            raise ValueError(f"curator model file is missing: {item.local_path}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != item.sha256:
            raise ValueError(
                f"curator model file differs from its manifest: {item.local_path}"
            )
        resolved.append((path, item.local_path, item.role))
    return resolved


def smoke_task(
    manifest_path: Path,
    toolchain: _Toolchain,
    *,
    package_root: Path | None = None,
    configs: list[str] | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    workers: int = 1,
) -> dict[str, Any]:
    """Parse and execute a byte-verified source module.

    This is an ingestion diagnostic. It does not evaluate an NL-to-TLA+
    candidate and must not contribute to an official benchmark score.
    """

    _validate_source_limits(timeout_seconds, workers)
    root = (package_root or package_root_from_manifest(manifest_path)).resolve()
    task, validation = validate_intake_task(manifest_path, package_root=root)
    attestation = _jar_attestation(toolchain)

    # A curator model file makes a pinned source runnable without touching the
    # imported bytes. Its configuration joins the declared ones, and its module
    # becomes available as an entry module.
    curator_files = _curator_model_files(task, root)
    curator_configs = [
        relative
        for _, relative, role in curator_files
        if role == "config"
    ]
    # A curator attaches a model configuration because the declared source
    # configurations do not run: the source ships none, or its overrides need a
    # name that no source module brings into scope. So a curator configuration
    # supersedes them rather than joining them, and the record names exactly
    # what ran.
    declared_configs = curator_configs or list(task.source_record.configs)
    selected_configs = list(declared_configs if configs is None else configs)
    unknown = sorted(set(selected_configs).difference(declared_configs))
    if unknown:
        raise ValueError(
            "requested configs are not declared by the task: " + ", ".join(unknown)
        )
    if len(selected_configs) != len(set(selected_configs)):
        raise ValueError("requested configs must be unique")

    module_files = _imported_module_files(task, root)
    curator_modules = [
        (path, relative) for path, relative, role in curator_files if role == "module"
    ]
    required_api = _required_api_diagnostic(task, root, module_files)
    root_name = PurePosixPath(task.source_record.root).name
    module_paths = {
        relative: path for path, relative in [*module_files, *curator_modules]
    }
    config_entries = {
        config: config_entry_module(task.source_record.root, config, module_paths)
        for config in selected_configs
    }
    with tempfile.TemporaryDirectory(prefix=f"tlabench-task-{task.task_id}-") as raw:
        work = Path(raw)
        copied_modules = _copy_flat([*module_files, *curator_modules], work)
        if root_name not in copied_modules:
            raise ValueError(f"imported root module is missing: {task.source_record.root}")

        entry_names = [root_name]
        entry_names.extend(
            PurePosixPath(entry).name
            for entry in config_entries.values()
            if PurePosixPath(entry).name != root_name
        )
        entry_names = list(dict.fromkeys(entry_names))
        sany_results = [
            (
                entry_name,
                toolchain.sany(
                    entry_name,
                    work,
                    timeout=min(60, timeout_seconds),
                ),
            )
            for entry_name in entry_names
        ]
        sany = sany_results[0][1]
        sany_ok = all(sany_succeeded(result) for _, result in sany_results)
        sany_by_entry = {
            entry_name: sany_succeeded(result)
            for entry_name, result in sany_results
        }
        runs: list[dict[str, Any]] = []
        for config in selected_configs:
            entry_name = PurePosixPath(config_entries[config]).name
            if not sany_by_entry[entry_name]:
                runs.append(
                    {
                        "config": config,
                        "entry_module": config_entries[config],
                        "attempted": False,
                        "passed": False,
                        "reason": "entry_module_sany_failed",
                        "exit_code": None,
                        "timed_out": False,
                        "duration_seconds": 0.0,
                        "states_found": None,
                        "distinct_states": None,
                        "action_counts": {},
                        "stdout_tail": "",
                        "stderr_tail": "",
                    }
                )
                continue
            # A curator configuration lives outside `upstream/`, so it does
            # not appear among the imported files.
            curator_config = next(
                (
                    path
                    for path, relative, role in curator_files
                    if role == "config" and relative == config
                ),
                None,
            )
            source = curator_config or _local_file_for_source(task, root, config)
            config_name = PurePosixPath(config).name
            shutil.copyfile(source, work / config_name)
            result = toolchain.tlc(
                entry_name,
                work,
                config_name,
                timeout_seconds,
                workers=workers,
                checker_access="all",
                coverage=True,
                check_deadlocks=task.source_record.check_deadlocks,
            )
            runs.append(
                {
                    "config": config,
                    "entry_module": config_entries[config],
                    "attempted": True,
                    **_process_summary(
                        result, passed=_tlc_succeeded(result), work=work
                    ),
                }
            )
            (work / config_name).unlink()

    execution_attempted = any(run["attempted"] for run in runs)
    required_action_reachability = _required_action_reachability(
        required_api, runs
    )
    # An empty run list must never pass. A source without a declared finite
    # configuration executes nothing, so the diagnostic has no evidence and
    # the record must stay negative.
    diagnostic_passed = (
        sany_ok
        and execution_attempted
        and all(run["passed"] for run in runs)
        and required_api["passed"] is not False
        and required_action_reachability["passed"] is not False
    )
    return {
        "schema_version": "2.0",
        "kind": "source_module_build_probe",
        "diagnostic_only": True,
        "task_id": task.task_id,
        "source_validation": validation,
        "inputs": stage1_input_digests(task, root),
        "toolchain": attestation,
        "limits": {
            "sany_timeout_seconds": min(60, timeout_seconds),
            "tlc_timeout_seconds_per_config": timeout_seconds,
            "workers": workers,
            "max_heap_mb": getattr(toolchain, "max_heap_mb", None),
            "check_deadlocks": task.source_record.check_deadlocks,
            "configs": selected_configs,
        },
        "sany": _process_summary(sany, passed=sany_succeeded(sany), work=work),
        "sany_entries": [
            {
                "entry_module": entry_name,
                **_process_summary(
                    result, passed=sany_succeeded(result), work=work
                ),
            }
            for entry_name, result in sany_results
        ],
        "tlc": runs,
        "execution_attempted": execution_attempted,
        "diagnostic_passed": diagnostic_passed,
        "checks": {
            "package": validation.get("valid") is True,
            "sany": sany_ok,
            "original_tlc": execution_attempted
            and all(run["passed"] for run in runs),
            "state_reached": execution_attempted
            and all((run.get("distinct_states") or 0) > 0 for run in runs),
            "action_coverage_observed": execution_attempted
            and any(bool(run.get("action_counts")) for run in runs),
            "required_api": required_api["passed"],
            "required_action_reachability": required_action_reachability[
                "passed"
            ],
        },
        "required_api": required_api,
        "required_action_reachability": required_action_reachability,
        "limitations": [
            "This checks file integrity, parsing, and declared TLC configurations only.",
            "It does not test natural-language reconstruction or compare behavior.",
            "It must not be counted as a benchmark task pass.",
        ],
    }


def _candidate_files(candidate_root: Path) -> list[Path]:
    if not candidate_root.is_dir():
        raise ValueError(f"candidate directory does not exist: {candidate_root}")
    files = sorted(
        path for path in candidate_root.rglob("*") if path.is_file() or path.is_symlink()
    )
    if any(path.is_symlink() for path in files):
        raise ValueError("candidate packages may not contain symlinks")
    selected = [path for path in files if path.suffix in {".tla", ".cfg"}]
    if len(selected) > MAX_CANDIDATE_FILES:
        raise ValueError(
            f"candidate exceeds the {MAX_CANDIDATE_FILES}-file diagnostic limit"
        )
    total = sum(path.stat().st_size for path in selected)
    if total > MAX_CANDIDATE_BYTES:
        raise ValueError(
            f"candidate exceeds the {MAX_CANDIDATE_BYTES}-byte diagnostic limit"
        )
    return selected


def diagnose_task_candidate(
    manifest_path: Path,
    candidate_root: Path,
    toolchain: _Toolchain,
    *,
    package_root: Path | None = None,
    config: str | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Build and optionally run a candidate without making behavior claims."""

    _validate_timeout(timeout_seconds)
    task_root = (package_root or package_root_from_manifest(manifest_path)).resolve()
    task, _ = validate_intake_task(manifest_path, package_root=task_root)
    if task.curator_status not in PROMPT_READY_STATUSES:
        raise ValueError("candidate diagnostics require a prompt-ready task")
    attestation = _jar_attestation(toolchain)
    candidate_root = candidate_root.resolve()
    files = _candidate_files(candidate_root)

    solutions = [path for path in files if path.name == "Solution.tla"]
    if len(solutions) != 1 or solutions[0] != candidate_root / "Solution.tla":
        raise ValueError("candidate must contain exactly one top-level Solution.tla")

    selected_config: Path | None
    if config is None:
        default = candidate_root / "Solution.cfg"
        selected_config = default if default.is_file() else None
    else:
        relative = PurePosixPath(config)
        if relative.is_absolute() or ".." in relative.parts or "\\" in config:
            raise ValueError("candidate config must be a safe relative path")
        selected_config = (candidate_root / config).resolve()
        try:
            selected_config.relative_to(candidate_root)
        except ValueError as exc:
            raise ValueError("candidate config escapes candidate root") from exc
        if not selected_config.is_file() or selected_config.suffix != ".cfg":
            raise ValueError(f"candidate config does not exist: {config}")
        if selected_config.is_symlink():
            raise ValueError("candidate config may not be a symlink")

    module_files = [
        (path, path.relative_to(candidate_root).as_posix())
        for path in files
        if path.suffix == ".tla"
    ]
    required_api = _required_api_diagnostic(task, task_root, module_files)
    with tempfile.TemporaryDirectory(
        prefix=f"tlabench-candidate-{task.task_id}-"
    ) as raw:
        work = Path(raw)
        _copy_flat(module_files, work)
        sany = toolchain.sany(
            "Solution.tla",
            work,
            timeout=min(60, timeout_seconds),
        )
        sany_ok = sany_succeeded(sany)
        tlc_summary: dict[str, Any] | None = None
        if sany_ok and selected_config is not None:
            shutil.copyfile(selected_config, work / selected_config.name)
            result = toolchain.tlc(
                "Solution.tla",
                work,
                selected_config.name,
                timeout_seconds,
                workers=1,
                checker_access="all",
                coverage=True,
                check_deadlocks=task.source_record.check_deadlocks,
            )
            tlc_summary = {
                "config": selected_config.relative_to(candidate_root).as_posix(),
                **_process_summary(result, passed=_tlc_succeeded(result), work=work),
            }

    execution_attempted = sany_ok and selected_config is not None
    reachability_runs = [tlc_summary] if tlc_summary is not None else []
    required_action_reachability = _required_action_reachability(
        required_api, reachability_runs
    )
    diagnostic_passed = (
        sany_ok
        and (tlc_summary is None or bool(tlc_summary["passed"]))
        and required_api["passed"] is not False
        and required_action_reachability["passed"] is not False
    )
    return {
        "schema_version": "1.0",
        "kind": "candidate_build_execution_diagnostic",
        "diagnostic_only": True,
        "official_pass": None,
        "behavior_score": None,
        "behavior_equivalence_assessed": False,
        "task_id": task.task_id,
        "toolchain": attestation,
        "limits": {
            "sany_timeout_seconds": min(60, timeout_seconds),
            "tlc_timeout_seconds": timeout_seconds,
            "workers": 1,
            "check_deadlocks": task.source_record.check_deadlocks,
            "max_candidate_files": MAX_CANDIDATE_FILES,
            "max_candidate_bytes": MAX_CANDIDATE_BYTES,
        },
        "sany": _process_summary(sany, passed=sany_ok, work=work),
        "tlc": tlc_summary,
        "checks": {
            "package": True,
            "sany": sany_ok,
            "execution": bool(tlc_summary and tlc_summary["passed"]),
            "state_reached": bool(
                tlc_summary and (tlc_summary.get("distinct_states") or 0) > 0
            ),
            "action_coverage_observed": bool(
                tlc_summary and tlc_summary.get("action_counts")
            ),
            "required_api": required_api["passed"],
            "required_action_reachability": required_action_reachability[
                "passed"
            ],
        },
        "required_api": required_api,
        "required_action_reachability": required_action_reachability,
        "execution_attempted": execution_attempted,
        "diagnostic_passed": diagnostic_passed,
        "limitations": [
            "The candidate is not compared with the source module.",
            "A candidate can pass parsing and TLC but still have no behavior, omit required behavior, or be wrong.",
            "This result must not be converted into an official pass or behavior score.",
        ],
    }


def pinned_toolchain(
    jar: Path | None = None, *, max_heap_gb: int | None = None
) -> TlaToolchain:
    """Create and attest the local toolchain before starting diagnostics."""

    if max_heap_gb is not None and not 1 <= max_heap_gb <= MAX_HEAP_GB:
        raise ValueError(f"max_heap_gb must be between 1 and {MAX_HEAP_GB}")
    toolchain = TlaToolchain(
        jar,
        max_heap_mb=None if max_heap_gb is None else max_heap_gb * 1024,
    )
    _jar_attestation(toolchain)
    return toolchain
