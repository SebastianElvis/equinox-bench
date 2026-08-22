"""Source-derived negative controls for behavior comparison.

The controls modify a temporary candidate. They never modify an imported
source file. One control removes all nonstuttering steps. The other control
adds a finite, shape-changing step from an initial state. The evaluator must
detect the first control as omitted behavior and the second control as extra
behavior.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Sequence

from .behavior import ObservableBehaviorContract, rewrite_source_as_candidate


CONTROL_NEXT_OPERATOR = "TlaAgentBenchControlNext"


class BehaviorControl(StrEnum):
    """The two behavior differences that a negative control introduces."""

    OMIT_NONSTUTTERING_BEHAVIOR = "omit_nonstuttering_behavior"
    ADD_INITIAL_SHAPE_CHANGE = "add_initial_shape_change_behavior"


@dataclass(frozen=True)
class SourceDerivedControl:
    """A temporary candidate and the contract that selects its next action."""

    candidate: str
    contract: ObservableBehaviorContract


def source_derived_control(
    source: str,
    contract: ObservableBehaviorContract,
    control: BehaviorControl,
    *,
    inherited_modules: Sequence[str] = (),
) -> SourceDerivedControl:
    """Return one mechanical mutation of a source-derived candidate.

    `inherited_modules` carries the text of every module the source root
    reaches, so the rewriter can read an inherited operator and an instantiated
    module's declarations.
    """

    candidate = rewrite_source_as_candidate(
        source, contract, inherited_modules=inherited_modules
    )
    if re.search(rf"\b{re.escape(CONTROL_NEXT_OPERATOR)}\b", candidate):
        raise ValueError(
            f"source-derived candidate already declares {CONTROL_NEXT_OPERATOR}"
        )

    if control is BehaviorControl.OMIT_NONSTUTTERING_BEHAVIOR:
        expression = "FALSE"
    elif control is BehaviorControl.ADD_INITIAL_SHAPE_CHANGE:
        changed = contract.variables[0]
        unchanged = contract.variables[1:]
        terms = [
            f"/\\ {contract.init_operator}",
            f"/\\ {changed}' = <<{changed}>>",
        ]
        if unchanged:
            terms.append(f"/\\ UNCHANGED <<{', '.join(unchanged)}>>")
        expression = (
            f"({contract.next_operator}) \\/\n    "
            + "\n    ".join(terms)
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
    controlled_payload = {
        **contract.model_dump(mode="json"),
        "wrapper_next_operator_path": [CONTROL_NEXT_OPERATOR],
    }
    if control is BehaviorControl.ADD_INITIAL_SHAPE_CHANGE:
        # The control adds one candidate state with a different value shape.
        # A candidate-side source constraint can reject that state, or it can
        # fail while it evaluates the changed value. Remove only the temporary
        # candidate constraint so the comparison must observe the extra state.
        controlled_payload["wrapper_state_constraint"] = None
        controlled_payload["wrapper_state_constraints"] = []
    controlled_contract = ObservableBehaviorContract.model_validate(
        controlled_payload
    )
    return SourceDerivedControl(
        candidate=candidate,
        contract=controlled_contract,
    )
