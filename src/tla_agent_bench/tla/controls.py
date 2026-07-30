"""Source-derived negative controls for behavior comparison.

The controls modify a temporary candidate. They never modify an imported
source file. One control removes all nonstuttering steps. The other control
adds a reset to an initial state. The evaluator must detect the first control
as omitted behavior and the second control as extra behavior.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from .behavior import ObservableBehaviorContract, rewrite_source_as_candidate


CONTROL_NEXT_OPERATOR = "TlaAgentBenchControlNext"


class BehaviorControl(StrEnum):
    """The two behavior differences that a negative control introduces."""

    OMIT_NONSTUTTERING_BEHAVIOR = "omit_nonstuttering_behavior"
    ADD_RESET_BEHAVIOR = "add_reset_behavior"


@dataclass(frozen=True)
class SourceDerivedControl:
    """A temporary candidate and the contract that selects its next action."""

    candidate: str
    contract: ObservableBehaviorContract


def source_derived_control(
    source: str,
    contract: ObservableBehaviorContract,
    control: BehaviorControl,
) -> SourceDerivedControl:
    """Return one mechanical mutation of a source-derived candidate."""

    candidate = rewrite_source_as_candidate(source, contract)
    if re.search(rf"\b{re.escape(CONTROL_NEXT_OPERATOR)}\b", candidate):
        raise ValueError(
            f"source-derived candidate already declares {CONTROL_NEXT_OPERATOR}"
        )

    if control is BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR:
        expression = "FALSE"
    elif control is BehaviorControl.ADD_RESET_BEHAVIOR:
        expression = (
            f"({contract.next_operator}) \\/ ({contract.init_operator})'"
        )
    else:  # pragma: no cover - StrEnum validation makes this defensive.
        raise ValueError(f"unsupported behavior control: {control}")

    endings = list(re.finditer(r"(?m)^={4,}\s*$", candidate))
    if not endings:
        raise ValueError("source-derived candidate has no module end")
    end = endings[-1].start()
    candidate = (
        candidate[:end].rstrip()
        + f"\n\n{CONTROL_NEXT_OPERATOR} == {expression}\n"
        + candidate[end:]
    )
    controlled_contract = ObservableBehaviorContract.model_validate(
        {
            **contract.model_dump(mode="json"),
            "wrapper_next_operator_path": [CONTROL_NEXT_OPERATOR],
        }
    )
    return SourceDerivedControl(
        candidate=candidate,
        contract=controlled_contract,
    )
