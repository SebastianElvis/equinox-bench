from __future__ import annotations

import re
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from pydantic import Field, model_validator

from .breadth import BreadthStatus, StrictModel, validate_breadth_task
from .breadth_eval import (
    DEFAULT_TIMEOUT_SECONDS,
    _Toolchain,
    _candidate_files,
    _copy_flat,
    _imported_module_files,
    _jar_attestation,
    _process_summary,
    _validate_timeout,
)
from .io import load_model
from .models import Identifier, ProcessResult
from .toolchain import sany_succeeded


_CFG_DIRECTIVE = re.compile(
    r"^(CONSTANTS?|SPECIFICATION|INIT|NEXT|INVARIANTS?|PROPERTIES?|"
    r"CONSTRAINTS?|ACTION_CONSTRAINTS?|VIEW|SYMMETRY|ALIAS|CHECK_DEADLOCK)\b",
    re.IGNORECASE,
)
_CFG_ASSIGNMENT = re.compile(r"^[A-Za-z][A-Za-z0-9_]*\s*(?:=|<-)")
_SEMANTIC_VIOLATION = re.compile(
    r"Invariant\s+SemanticAgreement\s+is\s+violated", re.IGNORECASE
)


class ObservableSemanticContract(StrictModel):
    """Identity projection contract for the first semantic breadth prototype."""

    schema_version: Literal["1.0"] = "1.0"
    oracle_module: Identifier
    candidate_module: Identifier = "Solution"
    constants: list[Identifier] = Field(default_factory=list)
    variables: list[Identifier] = Field(min_length=1)
    init_operator: Identifier = "Init"
    next_operator: Identifier = "Next"
    oracle_state_constraint: Identifier | None = None
    candidate_state_constraint: Identifier | None = None
    shared_scope_module: Identifier | None = None
    shared_scope_state_constraint: Identifier | None = None
    allow_stuttering: bool = True

    @model_validator(mode="after")
    def unique_and_disjoint_names(self) -> "ObservableSemanticContract":
        for label, values in (
            ("constant", self.constants),
            ("variable", self.variables),
        ):
            if len(values) != len(set(values)):
                raise ValueError(f"duplicate {label} name")
        overlap = sorted(set(self.constants).intersection(self.variables))
        if overlap:
            raise ValueError(
                "constants and variables must be disjoint: " + ", ".join(overlap)
            )
        if (self.shared_scope_module is None) != (
            self.shared_scope_state_constraint is None
        ):
            raise ValueError(
                "shared_scope_module and shared_scope_state_constraint "
                "must be declared together"
            )
        return self


def extract_constant_config(finite_config: str) -> str:
    """Retain only TLC CONSTANT/CONSTANTS blocks from an existing finite cfg."""

    retained: list[str] = []
    collecting = False
    for line in finite_config.splitlines():
        stripped = line.strip()
        # A CONSTANTS block may contain assignments named Init, Next, or
        # another config directive. Distinguish `Init <- ModelInit` from an
        # `INIT Init` section by the assignment token, not by indentation.
        match = _CFG_DIRECTIVE.match(stripped)
        assignment = collecting and _CFG_ASSIGNMENT.match(stripped)
        if match and not assignment:
            collecting = match.group(1).upper() in {"CONSTANT", "CONSTANTS"}
        if collecting:
            retained.append(line)
    return "\n".join(retained).strip()


def render_semantic_config(
    finite_config: str, *, state_constraint: str | None = None
) -> str:
    constants = extract_constant_config(finite_config)
    sections = [constants] if constants else []
    sections.extend(["SPECIFICATION Spec", "INVARIANT SemanticAgreement"])
    if state_constraint is not None:
        sections.append("CONSTRAINT SemanticStateConstraint")
    return "\n\n".join(sections) + "\n"


def _instance(
    alias: str,
    module: str,
    contract: ObservableSemanticContract,
) -> str:
    substitutions = [*contract.constants, *contract.variables]
    if not substitutions:
        return f"{alias} == INSTANCE {module}"
    rendered = ",\n        ".join(f"{name} <- {name}" for name in substitutions)
    return f"{alias} == INSTANCE {module}\n    WITH {rendered}"


def render_refinement_wrapper(
    *,
    module_name: str,
    source_module: str,
    target_module: str,
    contract: ObservableSemanticContract,
    source_state_constraint: str | None = None,
) -> str:
    """Generate an exhaustive source-to-target action-inclusion checker."""

    constants = (
        f"CONSTANTS {', '.join(contract.constants)}\n" if contract.constants else ""
    )
    variables = ", ".join([*contract.variables, "semanticViolation"])
    observable = ", ".join(contract.variables)
    source_next = f"Source!{contract.next_operator}"
    target_next = f"Target!{contract.next_operator}"
    if contract.allow_stuttering:
        source_next = f"({source_next} \\/ UNCHANGED observableVars)"
        target_next = f"({target_next} \\/ UNCHANGED observableVars)"
    constraint = ""
    if contract.shared_scope_module is not None:
        constraint = (
            f"\nINSTANCE {contract.shared_scope_module}\n"
            f"    WITH "
            + ",\n        ".join(
                f"{name} <- {name}"
                for name in [*contract.constants, *contract.variables]
            )
            + "\n\n"
            f"SemanticStateConstraint == "
            f"{contract.shared_scope_state_constraint}\n"
        )
    elif source_state_constraint is not None:
        constraint = f"\nSemanticStateConstraint == Source!{source_state_constraint}\n"
    return (
        f"---- MODULE {module_name} ----\n"
        f"{constants}"
        f"VARIABLES {variables}\n\n"
        f"observableVars == <<{observable}>>\n"
        f"allVars == <<{observable}, semanticViolation>>\n\n"
        f"{_instance('Source', source_module, contract)}\n\n"
        f"{_instance('Target', target_module, contract)}\n\n"
        f"Init ==\n"
        f"    /\\ Source!{contract.init_operator}\n"
        f"    /\\ semanticViolation = ~Target!{contract.init_operator}\n\n"
        f"Next ==\n"
        f"    /\\ {source_next}\n"
        f"    /\\ semanticViolation' = "
        f"(semanticViolation \\/ ~{target_next})\n\n"
        f"Spec == Init /\\ [][Next]_allVars\n\n"
        f"SemanticAgreement == ~semanticViolation\n"
        f"{constraint}"
        f"====\n"
    )


def _classify_tlc(
    result: ProcessResult,
) -> Literal["pass", "semantic_mismatch", "timeout", "infrastructure_error"]:
    if result.timed_out:
        return "timeout"
    if result.exit_code == 0:
        return "pass"
    output = result.stdout + "\n" + result.stderr
    if _SEMANTIC_VIOLATION.search(output):
        return "semantic_mismatch"
    return "infrastructure_error"


def _gate_summary(result: ProcessResult) -> dict[str, Any]:
    verdict = _classify_tlc(result)
    return {
        "verdict": verdict,
        **_process_summary(result, passed=verdict == "pass"),
    }


def _safe_package_file(path: Path, root: Path, *, label: str) -> Path:
    candidate = path if path.is_absolute() else root / path
    if candidate.is_symlink():
        raise ValueError(f"{label} must be a regular, non-symlink file")
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{label} must be inside the task package") from exc
    if not resolved.is_file():
        raise ValueError(f"{label} must be a regular, non-symlink file")
    return resolved


def evaluate_breadth_semantics(
    manifest_path: Path,
    candidate_root: Path,
    contract_path: Path,
    finite_config_path: Path,
    toolchain: _Toolchain,
    *,
    package_root: Path | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare finite oracle and candidate behavior in both directions.

    This prototype establishes equality of the complete contract state vector
    under a finite TLC configuration. It intentionally does not issue an
    official benchmark verdict.
    """

    _validate_timeout(timeout_seconds)
    root = (package_root or manifest_path.parent).resolve()
    task, _ = validate_breadth_task(manifest_path, package_root=root)
    if task.status not in {BreadthStatus.PROMPT_READY, BreadthStatus.EVAL_READY}:
        raise ValueError(
            "semantic comparison requires status=prompt_ready or status=eval_ready"
        )
    attestation = _jar_attestation(toolchain)
    contract_file = _safe_package_file(contract_path, root, label="contract")
    config_file = _safe_package_file(finite_config_path, root, label="finite config")
    contract = load_model(contract_file, ObservableSemanticContract)
    scope_file: Path | None = None
    if contract.shared_scope_module is not None:
        scope_file = _safe_package_file(
            contract_file.parent / f"{contract.shared_scope_module}.tla",
            root,
            label="shared scope module",
        )

    candidate_root = candidate_root.resolve()
    candidate_files = _candidate_files(candidate_root)
    expected_solution = candidate_root / f"{contract.candidate_module}.tla"
    solutions = [
        path
        for path in candidate_files
        if path.name == f"{contract.candidate_module}.tla"
    ]
    if len(solutions) != 1 or solutions[0] != expected_solution:
        raise ValueError(
            f"candidate must contain exactly one top-level "
            f"{contract.candidate_module}.tla"
        )

    module_files = _imported_module_files(task, root)
    candidate_modules = [
        (path, path.relative_to(candidate_root).as_posix())
        for path in candidate_files
        if path.suffix == ".tla"
    ]
    directions = (
        (
            "oracle_behavior_in_candidate",
            "SemanticOracleToCandidate",
            contract.oracle_module,
            contract.candidate_module,
            contract.oracle_state_constraint,
        ),
        (
            "candidate_behavior_in_oracle",
            "SemanticCandidateToOracle",
            contract.candidate_module,
            contract.oracle_module,
            contract.candidate_state_constraint,
        ),
    )
    gates: dict[str, dict[str, Any]] = {}
    finite_config = config_file.read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(
        prefix=f"tlabench-semantic-{task.task_id}-"
    ) as raw:
        work = Path(raw)
        copied = _copy_flat(module_files, work)
        candidate_names = {
            PurePosixPath(relative).name for _, relative in candidate_modules
        }
        collisions = sorted(set(copied).intersection(candidate_names))
        if collisions:
            raise ValueError(
                "candidate module collides with imported oracle module: "
                + ", ".join(collisions)
            )
        _copy_flat(candidate_modules, work)
        if scope_file is not None:
            if scope_file.name in copied or scope_file.name in candidate_names:
                raise ValueError(
                    "shared scope module collides with an imported or candidate "
                    f"module: {scope_file.name}"
                )
            _copy_flat([(scope_file, scope_file.name)], work)
        oracle_filename = f"{contract.oracle_module}.tla"
        if oracle_filename not in copied:
            raise ValueError(
                f"oracle module is not present in imported files: {oracle_filename}"
            )

        for gate_name, wrapper_name, source, target, constraint in directions:
            wrapper_file = work / f"{wrapper_name}.tla"
            wrapper_file.write_text(
                render_refinement_wrapper(
                    module_name=wrapper_name,
                    source_module=source,
                    target_module=target,
                    contract=contract,
                    source_state_constraint=constraint,
                ),
                encoding="utf-8",
            )
            cfg_name = f"{wrapper_name}.cfg"
            (work / cfg_name).write_text(
                render_semantic_config(
                    finite_config,
                    state_constraint=(
                        contract.shared_scope_state_constraint or constraint
                    ),
                ),
                encoding="utf-8",
            )
            sany = toolchain.sany(
                wrapper_file.name, work, timeout=min(60, timeout_seconds)
            )
            sany_ok = sany_succeeded(sany)
            gate: dict[str, Any] = {
                "sany": _process_summary(sany, passed=sany_ok),
                "tlc": None,
                "verdict": "infrastructure_error",
                "passed": False,
            }
            if sany_ok:
                tlc = toolchain.tlc(
                    wrapper_file.name,
                    work,
                    cfg_name,
                    timeout_seconds,
                    workers=1,
                    check_deadlocks=False,
                )
                gate["tlc"] = _gate_summary(tlc)
                gate["verdict"] = gate["tlc"]["verdict"]
                gate["passed"] = gate["verdict"] == "pass"
            gates[gate_name] = gate

    semantic_pass = all(gate["passed"] for gate in gates.values())
    semantic_comparison_succeeded = all(
        gate["verdict"] in {"pass", "semantic_mismatch"} for gate in gates.values()
    )
    return {
        "schema_version": "1.0",
        "kind": "bounded_bidirectional_semantic_refinement_prototype",
        "diagnostic_only": True,
        "official_pass": None,
        "semantic_pass": semantic_pass if semantic_comparison_succeeded else None,
        "semantic_equivalence_assessed": semantic_comparison_succeeded,
        "task_id": task.task_id,
        "contract": contract.model_dump(mode="json"),
        "toolchain": attestation,
        "finite_config": config_file.relative_to(root).as_posix(),
        "gates": gates,
        "limitations": [
            "The declared variables must be the complete state vector of both modules; existential projection over auxiliary state is not implemented.",
            "The verdict covers only finite, exhaustive safety behavior under the supplied TLC constants and optional source state constraints.",
            "Safety predicates, liveness, fairness sensitivity, action coverage, mutants, robustness, and additional configurations remain separate gates.",
            "A semantic pass from this prototype is necessary evidence, not an official benchmark pass.",
        ],
    }
