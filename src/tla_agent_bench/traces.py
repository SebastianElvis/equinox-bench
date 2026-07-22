from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from .models import Identifier, StrictModel


class TraceStep(StrictModel):
    action: Identifier
    arguments: list[str] = Field(default_factory=list)
    pre: dict[Identifier, str] = Field(default_factory=dict)
    post: dict[Identifier, str] = Field(default_factory=dict)


class TraceWitness(StrictModel):
    witness_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    kind: Literal["positive", "negative"]
    description: str = Field(min_length=1)
    steps: list[TraceStep] = Field(min_length=1)
    config: Literal["small", "medium", "edge"] = "small"
    machine_validated: bool = False
    audit_result_digest: str | None = Field(
        default=None, pattern=r"^sha256:[0-9a-f]{64}$"
    )

    @model_validator(mode="after")
    def audit_required(self) -> "TraceWitness":
        if self.machine_validated and self.audit_result_digest is None:
            raise ValueError("machine-validated traces require an audit digest")
        return self


class TraceCorpus(StrictModel):
    schema_version: str = "1.0"
    task_id: str
    witnesses: list[TraceWitness]


def trace_module_name(witness_id: str) -> str:
    words = re.split(r"[^A-Za-z0-9]+", witness_id)
    return "Trace" + "".join(word.capitalize() for word in words if word)


def trace_model_values(witness: TraceWitness) -> list[str]:
    def unquoted_model_values(expression: str) -> set[str]:
        without_strings = re.sub(r'"(?:[^"\\]|\\.)*"', "", expression)
        return set(re.findall(r"\b[A-Za-z][A-Za-z_]*\d+\b", without_strings))

    return sorted(
        {
            token
            for step in witness.steps
            for expression in [
                *step.arguments,
                *step.pre.values(),
                *step.post.values(),
            ]
            for token in unquoted_model_values(expression)
        }
    )


def generate_trace_config(source: Path, witness: TraceWitness) -> str:
    """Create a TLC config for a generated trace monitor.

    Constant assignments and model values are retained from the task's public
    configuration; candidate-authored specification and property directives
    are replaced by the hidden monitor's directives.
    """
    retained = [
        line
        for line in source.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith(("SPECIFICATION", "INVARIANT", "PROPERTY"))
    ]
    assignments = "".join(
        f"CONSTANT {value} = {value}\n" for value in trace_model_values(witness)
    )
    return (
        assignments
        + "\n".join(retained)
        + "\nSPECIFICATION MonitorSpec\nINVARIANT TraceNotCompleted\n"
    )


def generate_trace_monitor(
    module_name: Identifier,
    observable_variables: list[Identifier],
    witness: TraceWitness,
) -> str:
    """Generate a hidden TLC reachability monitor for an exact projected trace.

    The generated module synchronizes every monitor advance with the required
    candidate action. Candidate auxiliary state remains governed by that action,
    while only the public observable post-state is constrained.
    """
    observable_tuple = f"<<{', '.join(observable_variables)}>>"
    model_values = trace_model_values(witness)
    branches: list[str] = []
    for index, step in enumerate(witness.steps):
        arguments = ", ".join(step.arguments)
        call = f"{step.action}({arguments})" if step.arguments else step.action
        clauses = [
            f"/\\ monitor = {index}",
            *[f"/\\ {name} = {expression}" for name, expression in step.pre.items()],
            f"/\\ {call}",
            *[f"/\\ {name}' = {expression}" for name, expression in step.post.items()],
            f"/\\ monitor' = {index + 1}",
        ]
        branches.append("    \\/ " + "\n       ".join(clauses))
    branches.append(
        "    \\/ /\\ monitor = TraceLength\n"
        "       /\\ Next\n"
        "       /\\ UNCHANGED monitor"
    )
    return "\n".join(
        [
            f"---------------- MODULE {module_name} ----------------",
            "EXTENDS Solution, Naturals",
            *(["CONSTANTS " + ", ".join(model_values)] if model_values else []),
            "",
            "VARIABLE monitor",
            f"TraceLength == {len(witness.steps)}",
            f"ObservableTuple == {observable_tuple}",
            "MonitorVars == <<ObservableTuple, monitor>>",
            "",
            "MonitorInit == Init /\\ monitor = 0",
            "MonitorNext ==",
            *branches,
            "",
            "MonitorSpec == MonitorInit /\\ [][MonitorNext]_MonitorVars",
            "TraceNotCompleted == monitor # TraceLength",
            "",
            "=" * 64,
            "",
        ]
    )


def generate_positive_trace_monitor(
    module_name: Identifier,
    observable_variables: list[Identifier],
    witness: TraceWitness,
) -> str:
    if witness.kind != "positive":
        raise ValueError("positive monitor generation requires a positive witness")
    return generate_trace_monitor(module_name, observable_variables, witness)
