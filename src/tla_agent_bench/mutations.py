from __future__ import annotations

from enum import StrEnum

from pydantic import Field, model_validator

from .models import StrictModel


class MutationKind(StrEnum):
    DROPPED_GUARD = "dropped_guard"
    QUORUM_THRESHOLD = "quorum_threshold"
    STALE_EPOCH = "stale_epoch"
    DUPLICATE_MESSAGE = "duplicate_message"
    REORDERED_MESSAGE = "reordered_message"
    MISSING_ACKNOWLEDGEMENT = "missing_acknowledgement"
    SPLIT_ATOMIC_ACTION = "split_atomic_action"
    OMITTED_RECOVERY_STATE = "omitted_recovery_state"
    INVALID_RECLAMATION = "invalid_reclamation"
    REORDERED_MEMORY_OPERATION = "reordered_memory_operation"
    WEAKENED_FAIRNESS = "weakened_fairness"
    FAULT_MODEL_OMISSION = "fault_model_omission"


class MutantRecord(StrictModel):
    mutant_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    kind: MutationKind
    description: str = Field(min_length=1)
    changed_assumption: str = Field(min_length=1)
    distinguishing_witness: str = Field(min_length=1)
    machine_distinguished: bool = False
    audit_result_digest: str | None = Field(
        default=None, pattern=r"^sha256:[0-9a-f]{64}$"
    )
    failed_gates: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def evidence_required(self) -> "MutantRecord":
        if self.machine_distinguished and (
            self.audit_result_digest is None or not self.failed_gates
        ):
            raise ValueError(
                "machine-distinguished mutants require an audit digest and failed gates"
            )
        return self


class MutantCorpus(StrictModel):
    schema_version: str = "1.0"
    task_id: str
    mutants: list[MutantRecord]


MUTATION_CATALOG: dict[MutationKind, str] = {
    MutationKind.DROPPED_GUARD: "Remove one enabling condition from a transition.",
    MutationKind.QUORUM_THRESHOLD: "Change a strict or intersecting quorum threshold.",
    MutationKind.STALE_EPOCH: "Permit a message or write from an obsolete epoch.",
    MutationKind.DUPLICATE_MESSAGE: "Process a duplicate as a new protocol event.",
    MutationKind.REORDERED_MESSAGE: "Admit an ordering forbidden by the delivery model.",
    MutationKind.MISSING_ACKNOWLEDGEMENT: "Advance without a required acknowledgement.",
    MutationKind.SPLIT_ATOMIC_ACTION: "Expose an intermediate state of an atomic step.",
    MutationKind.OMITTED_RECOVERY_STATE: "Forget persistent or recovery metadata.",
    MutationKind.INVALID_RECLAMATION: "Reclaim an object while it remains protected.",
    MutationKind.REORDERED_MEMORY_OPERATION: "Move an operation across a required fence.",
    MutationKind.WEAKENED_FAIRNESS: "Replace required strong or weak fairness.",
    MutationKind.FAULT_MODEL_OMISSION: "Treat a faulty component as always correct.",
}
