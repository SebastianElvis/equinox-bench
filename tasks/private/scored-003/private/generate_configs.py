#!/usr/bin/env python3
"""Generate private evaluator configurations for scored-003."""

from pathlib import Path
import yaml

HERE = Path(__file__).resolve().parent

constants = {
    "small": """CONSTANTS Proc={p0,p1} Node={head,tail,n0,n1,n2,n3} Key={k0,k1} Value={v0}
HeadNode=head TailNode=tail LowNode=n0 HighNode=n1 SpareNode=n2
LowKey=k0 HighKey=k1 InitValue=v0 MaxTS=4 MaxEpoch=2 None=None
""",
    "medium": """CONSTANTS Proc={a0,b0} Node={h0,t0,x0,x1,x2,x3} Key={lo0,hi0} Value={z0}
HeadNode=h0 TailNode=t0 LowNode=x0 HighNode=x1 SpareNode=x2
LowKey=lo0 HighKey=hi0 InitValue=z0 MaxTS=5 MaxEpoch=2 None=nil0
""",
    "edge": """CONSTANTS Proc={u0} Node={first,last,m0,m1,m2,m3} Key={left,right} Value={w0,w1}
HeadNode=first TailNode=last LowNode=m0 HighNode=m1 SpareNode=m2
LowKey=left HighKey=right InitValue=w0 MaxTS=4 MaxEpoch=3 None=absent
""",
}


def success(scope, constraint, invariant="HiddenSafety", prop=None):
    text = constants[scope] + "SPECIFICATION Spec\n"
    text += f"CONSTRAINT {constraint}\n"
    text += "INVARIANT TypeOK\n"
    text += f"INVARIANT {invariant}\n"
    if prop:
        text += f"PROPERTY {prop}\n"
    text += "CHECK_DEADLOCK FALSE\n"
    return text


def reach(operator, scope="small", constraint="SmallConstraint"):
    return constants[scope] + f"""SPECIFICATION Spec
CONSTRAINT {constraint}
INVARIANT {operator}
CHECK_DEADLOCK FALSE
"""


for scope, constraint in [
    ("small", "SmallConstraint"),
    ("medium", "MediumConstraint"),
    ("edge", "EdgeConstraint"),
]:
    (HERE / f"success-{scope}.cfg").write_text(
        success(scope, constraint), encoding="utf-8"
    )

(HERE / "liveness-safety-only.cfg").write_text(
    success("small", "CoreConstraint", prop="Liveness"), encoding="utf-8"
)
(HERE / "success-core.cfg").write_text(
    success("small", "CoreConstraint"), encoding="utf-8"
)

reach_checks = {
    "begin-insert": "NeverBeginInsert",
    "search-insert": "NeverSearchInsert",
    "link-insert": "NeverLinkInsert",
    "begin-remove": "NeverBeginRemove",
    "search-remove": "NeverSearchRemove",
    "mark-remove": "NeverMarkRemove",
    "prepare-trim": "NeverPrepareTrim",
    "commit-trim": "NeverCommitTrim",
    "help-timestamp": "NeverHelpTimestamp",
    "begin-range": "NeverBeginRange",
    "read-next": "NeverReadNext",
    "validate-next": "NeverValidateNext",
    "follow-prior": "NeverFollowPrior",
    "validate-prior": "NeverValidatePrior",
    "collect-range": "NeverCollectRange",
    "finish-range": "NeverFinishRange",
    "retire": "NeverRetire",
    "reallocate": "NeverReallocate",
    "rollback": "NeverRollback",
}
for name, operator in reach_checks.items():
    (HERE / f"reach-{name}.cfg").write_text(reach(operator), encoding="utf-8")

checks = [
    {"id": "execute-small", "gate": "execution", "module": "Check.tla",
     "config": "success-small.cfg", "expected": "success", "timeout_seconds": 120,
     "max_states": 3000000, "check_deadlocks": False,
     "description": "Exhaust the three-operation two-process safety scope."},
    {"id": "execute-medium", "gate": "execution", "module": "Check.tla",
     "config": "success-medium.cfg", "expected": "success", "timeout_seconds": 600,
     "max_states": 5000000, "check_deadlocks": False,
     "description": "Exhaust the exact public renamed longer-clock three-operation scope."},
    {"id": "execute-edge", "gate": "execution", "module": "Check.tla",
     "config": "success-edge.cfg", "expected": "success", "timeout_seconds": 300,
     "max_states": 3000000, "check_deadlocks": False,
     "description": "Exhaust the exact public singleton-process, two-value, three-epoch edge scope."},
]
for name, operator in reach_checks.items():
    checks.append({
        "id": f"reach-{name}", "gate": "non_vacuity", "module": "Check.tla",
        "config": f"reach-{name}.cfg", "expected": "invariant_violation",
        "timeout_seconds": 120, "check_deadlocks": False,
        "description": f"Machine-check reachability of required action evidence {operator}.",
    })
checks.extend([
    {"id": "include-required-prior", "gate": "positive_inclusion", "module": "Check.tla",
     "config": "reach-follow-prior.cfg", "expected": "invariant_violation",
     "timeout_seconds": 120, "check_deadlocks": False,
     "description": "The intended prior-history traversal is admitted."},
    {"id": "exclude-near-misses", "gate": "negative_exclusion", "module": "Check.tla",
     "config": "success-core.cfg", "expected": "success", "timeout_seconds": 120,
     "max_states": 1000000, "check_deadlocks": False,
     "description": "Hidden safety predicates reject the audited near-miss corpus."},
    {"id": "include-prior-snapshot", "gate": "under_specification", "module": "Check.tla",
     "config": "reach-validate-prior.cfg", "expected": "invariant_violation",
     "timeout_seconds": 120, "check_deadlocks": False,
     "description": "Admit a snapshot reconstructed through immutable prior history."},
    {"id": "reject-invalid-projections", "gate": "over_specification", "module": "Check.tla",
     "config": "success-core.cfg", "expected": "success", "timeout_seconds": 120,
     "max_states": 1000000, "check_deadlocks": False,
     "description": "Exhaust projected behaviors against version and rollback invariants."},
    {"id": "hidden-safety", "gate": "safety", "module": "Check.tla",
     "config": "success-core.cfg", "expected": "success", "timeout_seconds": 120,
     "max_states": 1000000, "check_deadlocks": False,
     "description": "Check range-version equality, lifecycle clearing, and history shape."},
    {"id": "safety-only-liveness", "gate": "liveness", "module": "Check.tla",
     "config": "liveness-safety-only.cfg", "expected": "success", "timeout_seconds": 120,
     "max_states": 1000000, "check_deadlocks": False,
     "description": "Confirm the explicitly scoped Liveness == TRUE contract."},
    {"id": "identity-and-value-robustness", "gate": "robustness", "module": "Check.tla",
     "config": "success-edge.cfg", "expected": "success", "timeout_seconds": 300,
     "max_states": 3000000, "check_deadlocks": False,
     "description": "The exact public singleton-process, two-value, larger-epoch scope preserves safety."},
])

(HERE / "checks.yaml").write_text(
    yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "scored-003",
        "oracle_digest": None,
        "expected_action_coverage": [
            "BeginInsert", "SearchInsert", "LinkInsert", "BeginRemove",
            "SearchRemove", "MarkRemove", "PrepareTrim", "CommitTrim",
            "HelpTimestamp", "BeginRange", "ReadNext", "ValidateNext",
            "FollowPrior", "ValidatePrior", "CollectRange", "FinishRange",
            "RetireNode", "ReallocateNode", "Rollback",
        ],
        "minimum_mutants": 14,
        "positive_trace_count": 24,
        "negative_trace_count": 20,
        "fairness_lasso_count": 0,
        "checks": checks,
    }, sort_keys=False, width=120),
    encoding="utf-8",
)
