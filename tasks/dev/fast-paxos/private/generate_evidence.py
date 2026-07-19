#!/usr/bin/env python3
"""Generate configs, traces, goldens, and executable Fast Paxos mutants."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/fast-paxos"
PRIVATE = TASK / "private"
ORACLE = TASK / "oracle/Solution.tla"
GOLDEN = ROOT / "examples/submissions/fast-paxos/golden"
MUTANTS = ROOT / "curation/mutants/fast-paxos"


def step(action: str, *arguments: str, **post: str) -> dict:
    return {"action": action, "arguments": list(arguments), "post": post}


def witness(identifier: str, kind: str, description: str, steps: list[dict],
            config: str = "small") -> dict:
    return {
        "witness_id": identifier,
        "kind": kind,
        "description": description,
        "steps": steps,
        "config": config,
        "machine_validated": False,
        "audit_result_digest": None,
    }


S0 = step("Submit", "v0")
S1 = step("Submit", "v1")
F0 = step("StartFast", "0")
V00 = step("FastVote", "a0", "0", "v0")
V10 = step("FastVote", "a1", "0", "v0")
V20 = step("FastVote", "a2", "0", "v0")
V11 = step("FastVote", "a1", "0", "v1")
V21 = step("FastVote", "a2", "0", "v1")
P1 = step("Prepare", "1")
R01 = step("Promise", "a0", "1")
R11 = step("Promise", "a1", "1")
R21 = step("Promise", "a2", "1")
REC0 = step(
    "Recover", "1",
    classicReq='classicReq \\cup {[bal |-> 1, val |-> v0]}',
)
REC1 = step(
    "Recover", "1",
    classicReq='classicReq \\cup {[bal |-> 1, val |-> v1]}',
)
C01 = step("ClassicVote", "a0", "1")
C11 = step("ClassicVote", "a1", "1")
C21 = step("ClassicVote", "a2", "1")
L0 = step("Learn", "v0")
L1 = step("Learn", "v1")

fast_path = [S0, F0, V00, V10, V20]
fast_chosen = [*fast_path, L0]
collision_forced = [S0, S1, F0, V00, V10, V21, P1, R01, R11]
forced_recovery = [*collision_forced, REC0]
forced_chosen = [*forced_recovery, C01, C11]
free_collision = [S0, S1, F0, V00, V11, P1, R01, R11]
free_recovery = [*free_collision, REC1]

positive = [
    witness("positive-submit-v0", "positive", "A client proposes v0.", [S0]),
    witness("positive-submit-both", "positive", "Two concurrent client values are recorded.", [S0, S1]),
    witness("positive-open-fast", "positive", "A designated fast ballot opens.", [S0, F0]),
    witness("positive-first-fast-vote", "positive", "One acceptor votes directly in the fast ballot.", [S0, F0, V00]),
    witness("positive-two-equal-fast-votes", "positive", "Two acceptors cast the same fast value.", [S0, F0, V00, V10]),
    witness("positive-fast-quorum", "positive", "A fast quorum chooses v0.", fast_path),
    witness("positive-learn-fast", "positive", "A fast-chosen value is learned.", fast_chosen),
    witness("positive-collision", "positive", "Concurrent fast proposals collide.", [S0, S1, F0, V00, V11]),
    witness("positive-collision-third", "positive", "A third acceptor may support either side.", [S0, S1, F0, V00, V11, V20]),
    witness("positive-prepare-recovery", "positive", "The coordinator opens a higher classic recovery ballot.", [S0, F0, V00, P1]),
    witness("positive-first-promise", "positive", "A promise reports the acceptor's persisted fast vote.", [S0, F0, V00, P1, R01]),
    witness("positive-empty-promise", "positive", "An acceptor with no vote reports no prior ballot.", [S0, P1, R01]),
    witness("positive-promise-quorum", "positive", "A classic quorum completes phase one.", [*collision_forced]),
    witness("positive-forced-recovery", "positive", "Intersecting reports force the only potentially chosen value.", forced_recovery),
    witness("positive-forced-first-classic-vote", "positive", "The recovery value receives a classic vote.", [*forced_recovery, C01]),
    witness("positive-forced-classic-choice", "positive", "A classic quorum chooses the forced recovery value.", forced_chosen),
    witness("positive-learn-recovered", "positive", "The recovered choice is learned.", [*forced_chosen, L0]),
    witness("positive-free-collision", "positive", "Split intersection reports leave no possibly chosen value.", free_collision),
    witness("positive-free-recovery-v1", "positive", "The coordinator may pick v1 when no value could have been chosen.", free_recovery),
    witness("positive-free-recovery-v0", "positive", "The coordinator may instead pick v0 in the free case.", [*free_collision, REC0]),
    witness("positive-third-promise", "positive", "A non-minimal classic quorum may report.", [*collision_forced, R21]),
    witness("positive-third-classic-vote", "positive", "Every acceptor may vote for the recovery request.", [*forced_chosen, C21]),
    witness("positive-edge-fast", "positive", "A singleton fast quorum chooses and learns.", [S0, F0, V00, L0], "edge"),
    witness("positive-edge-recovery", "positive", "A singleton can recover through the classic ballot.", [S0, P1, R01, REC0, C01, L0], "edge"),
]

negative = [
    witness("negative-repeat-submit", "negative", "A proposal set does not repeat insertion.", [S0, S0]),
    witness("negative-start-classic-as-fast", "negative", "A classic ballot cannot use the fast start.", [S0, step("StartFast", "1")]),
    witness("negative-repeat-fast-start", "negative", "A fast ballot opens only once.", [S0, F0, F0]),
    witness("negative-fast-vote-before-start", "negative", "Fast voting requires an open ballot.", [S0, V00]),
    witness("negative-fast-vote-unproposed", "negative", "An acceptor cannot invent a client value.", [S0, F0, V11]),
    witness("negative-repeat-fast-vote", "negative", "An acceptor votes once per ballot.", [S0, S1, F0, V00, step("FastVote", "a0", "0", "v1")]),
    witness("negative-fast-vote-after-higher-promise", "negative", "A higher promise fences an old fast ballot.", [S0, F0, P1, R01, V00]),
    witness("negative-prepare-fast-ballot", "negative", "Recovery uses a classic ballot.", [step("Prepare", "0")]),
    witness("negative-repeat-prepare", "negative", "A recovery prepare is sent once.", [P1, P1]),
    witness("negative-promise-before-prepare", "negative", "A promise requires a prepare request.", [R01]),
    witness("negative-repeat-promise", "negative", "A promise strictly raises the acceptor's ballot.", [P1, R01, R01]),
    witness("negative-recover-one-promise", "negative", "One of three promises is not a classic quorum.", [S0, P1, R01, REC0]),
    witness("negative-recover-before-prepare", "negative", "Recovery needs quorum promises.", [S0, REC0]),
    witness("negative-forced-recovery-wrong-value", "negative", "Recovery cannot discard the only potentially chosen value.", [*collision_forced, REC1]),
    witness("negative-repeat-recovery", "negative", "A classic ballot has one coordinator request.", [*forced_recovery, REC0]),
    witness("negative-second-recovery-value", "negative", "A coordinator cannot send two values in one classic ballot.", [*forced_recovery, REC1]),
    witness("negative-classic-vote-before-request", "negative", "A classic vote needs the recovery request.", [C01]),
    witness("negative-classic-vote-fast-ballot", "negative", "Classic voting cannot target a fast ballot.", [step("ClassicVote", "a0", "0")]),
    witness("negative-classic-vote-after-higher-promise", "negative", "A vote below a later promise is fenced.", [S0, P1, R01, R11, REC0, step("Prepare", "2"), step("Promise", "a0", "2"), C01], "medium"),
    witness("negative-repeat-classic-vote", "negative", "An acceptor casts one classic vote per ballot.", [*forced_recovery, C01, C01]),
    witness("negative-learn-no-votes", "negative", "Opening a fast ballot does not choose.", [S0, F0, L0]),
    witness("negative-learn-fast-minority", "negative", "Two votes are short of the three-node fast quorum.", [S0, F0, V00, V10, L0]),
    witness("negative-learn-collision", "negative", "A collision without recovery is not learned.", [S0, S1, F0, V00, V11, L0]),
    witness("negative-learn-classic-minority", "negative", "One classic vote is not a classic quorum.", [*forced_recovery, C01, L0]),
]


SMALL = """CONSTANT
  Acceptor = {a0, a1, a2}
  Value = {v0, v1}
  ClassicQuorum = {{a0, a1}, {a0, a2}, {a1, a2}, {a0, a1, a2}}
  FastQuorum = {{a0, a1, a2}}
  FastBallot = {0}
  MaxBallot = 1
  None = None
"""

MEDIUM = """CONSTANT
  Acceptor = {a0, a1}
  Value = {v0, v1}
  ClassicQuorum = {{a0, a1}}
  FastQuorum = {{a0, a1}}
  FastBallot = {0}
  MaxBallot = 2
  None = None
"""

EDGE = """CONSTANT
  Acceptor = {a0}
  Value = {v0, v1}
  ClassicQuorum = {{a0}}
  FastQuorum = {{a0}}
  FastBallot = {0}
  MaxBallot = 1
  None = None
"""


def config(constants: str, *, spec: str = "Spec",
           invariants: tuple[str, ...] = ("TypeOK", "HiddenSafety"),
           properties: tuple[str, ...] = ()) -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}",
             "CONSTRAINT StateConstraint"]
    lines.extend(f"INVARIANT {name}" for name in invariants)
    lines.extend(f"PROPERTY {name}" for name in properties)
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_configs() -> None:
    for name, constants in (("small", SMALL), ("medium", MEDIUM), ("edge", EDGE)):
        write(TASK / f"public/{name}.cfg",
              config(constants, invariants=("TypeOK", "Safety"),
                     properties=("Liveness",)))
        write(PRIVATE / f"success-{name}.cfg", config(constants))

    reaches = {
        "submit": "NoSubmit",
        "fast-start": "NoFastStart",
        "fast-vote": "NoFastVote",
        "collision": "NoCollision",
        "prepare": "NoPrepare",
        "promise": "NoPromise",
        "recovery": "NoRecovery",
        "classic-vote": "NoClassicVote",
        "chosen": "NoChosen",
        "learn": "NoLearn",
        "forced-recovery": "NoForcedRecovery",
        "free-recovery": "NoFreeRecovery",
    }
    for name, invariant in reaches.items():
        write(PRIVATE / f"reach-{name}.cfg",
              config(SMALL, invariants=(invariant,)))

    write(PRIVATE / "liveness-candidate.cfg",
          config(EDGE, invariants=(), properties=("HiddenLiveness",)))
    write(PRIVATE / "liveness-required.cfg",
          config(EDGE, invariants=(), properties=("HiddenRequiredFairness",)))
    write(PRIVATE / "liveness-fair.cfg",
          config(EDGE, invariants=(),
                 properties=("PrepareEventually", "PromiseProgress",
                             "RecoveryProgress", "ClassicVoteProgress",
                             "HiddenLiveness")))
    write(PRIVATE / "liveness-no-fair.cfg",
          config(EDGE, spec="NoFairSpec", invariants=(),
                 properties=("PrepareEventually",)))
    write(PRIVATE / "liveness-no-promise.cfg",
          config(EDGE, spec="NoPromiseFairSpec", invariants=(),
                 properties=("PromiseProgress",)))
    write(PRIVATE / "liveness-no-recover.cfg",
          config(EDGE, spec="NoRecoverFairSpec", invariants=(),
                 properties=("RecoveryProgress",)))
    write(PRIVATE / "liveness-no-classic-vote.cfg",
          config(EDGE, spec="NoClassicVoteFairSpec", invariants=(),
                 properties=("ClassicVoteProgress",)))
    write(PRIVATE / "liveness-no-learn.cfg",
          config(EDGE, spec="NoLearnFairSpec", invariants=(),
                 properties=("HiddenLiveness",)))


def make_checks() -> None:
    checks: list[dict] = []

    def add(identifier: str, gate: str, cfg: str, expected: str,
            description: str, timeout: int = 120) -> None:
        checks.append({
            "id": identifier,
            "gate": gate,
            "module": "Check.tla",
            "config": cfg,
            "expected": expected,
            "timeout_seconds": timeout,
            "description": description,
        })

    add("execute-small", "execution", "success-small.cfg", "success",
        "Three acceptors exhaust the collision and recovery state space.")
    add("execute-medium", "execution", "success-medium.cfg", "success",
        "A second classic recovery ballot exercises ballot fencing.", 600)
    add("execute-edge", "execution", "success-edge.cfg", "success",
        "Singleton classic and fast quorums exhaust.")
    for name in (
        "submit", "fast-start", "fast-vote", "collision", "prepare",
        "promise", "recovery", "classic-vote", "chosen", "learn",
        "forced-recovery", "free-recovery",
    ):
        add(f"reach-{name}", "non_vacuity", f"reach-{name}.cfg",
            "invariant_violation", f"The {name} behavior is reachable.")
    add("positive-traces", "positive_inclusion", "success-small.cfg",
        "success", "All independently enumerated intended witnesses are admitted.")
    add("negative-traces", "negative_exclusion", "success-small.cfg",
        "success", "All protocol near misses are excluded.")
    add("bounded-inclusion", "under_specification", "success-small.cfg",
        "success", "The candidate admits the hidden bounded trace basis.")
    add("bounded-exclusion", "over_specification", "success-small.cfg",
        "success", "Projected candidate states obey the hidden transition model.")
    add("hidden-safety", "safety", "success-small.cfg", "success",
        "Fast/classic agreement and Lamport's recovery rule hold.")
    add("candidate-liveness", "liveness", "liveness-candidate.cfg", "success",
        "Every chosen value is eventually learned.")
    add("required-fairness", "liveness", "liveness-required.cfg", "success",
        "Every required public action has weak fairness.")
    add("fully-fair", "liveness", "liveness-fair.cfg", "success",
        "The complete singleton path progresses.")
    add("missing-all-fairness", "liveness", "liveness-no-fair.cfg",
        "temporal_violation", "Without fairness recovery need not start.")
    add("missing-promise", "liveness", "liveness-no-promise.cfg",
        "temporal_violation", "Without promise fairness phase one may stall.")
    add("missing-recover", "liveness", "liveness-no-recover.cfg",
        "temporal_violation", "Without coordinator fairness recovery may stall.")
    add("missing-classic-vote", "liveness", "liveness-no-classic-vote.cfg",
        "temporal_violation", "Without classic-vote fairness a request may stall.")
    add("missing-learn", "liveness", "liveness-no-learn.cfg",
        "temporal_violation", "Without learner fairness a choice may remain hidden.")
    add("robustness-medium", "robustness", "success-medium.cfg", "success",
        "A second classic recovery ballot preserves the verdict.", 600)
    add("robustness-edge", "robustness", "success-edge.cfg", "success",
        "The minimal legal quorum system preserves the verdict.")

    write(PRIVATE / "checks.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "fast-paxos",
        "positive_trace_count": len(positive),
        "negative_trace_count": len(negative),
        "minimum_mutants": 12,
        "fairness_lasso_count": 8,
        "checks": checks,
    }, sort_keys=False))

    cases = [
        ("candidate", "candidate-liveness", "candidate exact fairness", True),
        ("required", "required-fairness", "all required actions weakly fair", True),
        ("fully-fair", "fully-fair", "complete singleton fairness", True),
        ("no-fair", "missing-all-fairness", "no action fairness", False),
        ("no-promise", "missing-promise", "promise fairness omitted", False),
        ("no-recover", "missing-recover", "recovery fairness omitted", False),
        ("no-classic-vote", "missing-classic-vote", "classic vote fairness omitted", False),
        ("no-learn", "missing-learn", "learner fairness omitted", False),
    ]
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "fast-paxos",
        "cases": [{
            "case_id": case,
            "check_id": check,
            "fairness_variant": variant,
            "expected_liveness": expected,
            "description": f"Controlled Fast Paxos lasso: {variant}.",
        } for case, check, variant, expected in cases],
    }, sort_keys=False))


MUTATIONS = [
    ("weak-fast-quorum", "quorum_threshold",
     "A single fast vote is treated as a fast quorum.",
     "Fast decisions require every member of a fast quorum.",
     "negative-learn-fast-minority",
     "\\A a \\in Q : [acc |-> a, bal |-> b, val |-> v] \\in votes",
     "\\E a \\in Q : [acc |-> a, bal |-> b, val |-> v] \\in votes"),
    ("ignore-recovery-candidate", "stale_epoch",
     "Recovery ignores a value that could already have been chosen.",
     "A unique potential fast choice constrains recovery.",
     "negative-forced-recovery-wrong-value",
     "IN IF candidates = {} THEN TRUE ELSE v \\in candidates",
     "IN TRUE"),
    ("fast-vote-unproposed", "dropped_guard",
     "A fast acceptor invents an unsubmitted value.",
     "Fast values originate in client proposals.",
     "negative-fast-vote-unproposed",
     "/\\ v \\in proposed\n    /\\ b >= maxPromised[a]",
     "/\\ TRUE\n    /\\ b >= maxPromised[a]"),
    ("fast-vote-below-promise", "stale_epoch",
     "A lower fast ballot bypasses a higher promise.",
     "Promises fence lower fast ballots.",
     "negative-fast-vote-after-higher-promise",
     "/\\ b >= maxPromised[a]\n    /\\ ~ \\E m \\in votes",
     "/\\ TRUE\n    /\\ ~ \\E m \\in votes"),
    ("double-fast-vote", "dropped_guard",
     "An acceptor may vote for two fast values in one ballot.",
     "Each acceptor casts at most one vote per ballot.",
     "negative-repeat-fast-vote",
     "/\\ ~ \\E m \\in votes : m.acc = a /\\ m.bal = b\n    /\\ maxPromised'",
     "/\\ TRUE\n    /\\ maxPromised'"),
    ("promise-not-strict", "stale_epoch",
     "A promise may repeat its current ballot with new history.",
     "Promises strictly raise the promised ballot.",
     "negative-repeat-promise",
     "/\\ b > maxPromised[a]\n    /\\ maxPromised'",
     "/\\ b >= maxPromised[a]\n    /\\ maxPromised'"),
    ("promise-forgets-vote", "stale_epoch",
     "A promise erases its persisted fast vote.",
     "Recovery reports the acceptor's highest persisted vote.",
     "positive-forced-recovery",
     "prevBal |-> PriorBallot(a), prevVal |-> PriorValue(a)",
     "prevBal |-> -1, prevVal |-> None"),
    ("multiple-recovery-requests", "dropped_guard",
     "A coordinator sends conflicting requests in one classic ballot.",
     "One classic ballot carries one recovery value.",
     "negative-second-recovery-value",
     "/\\ ~ \\E p \\in classicReq : p.bal = b\n    /\\ \\E v",
     "/\\ TRUE\n    /\\ \\E v"),
    ("classic-vote-below-promise", "stale_epoch",
     "A classic vote bypasses a higher promise.",
     "Classic voting respects the maximum promised ballot.",
     "negative-classic-vote-after-higher-promise",
     "/\\ b >= maxPromised[a]\n         /\\ ~ \\E m \\in votes",
     "/\\ TRUE\n         /\\ ~ \\E m \\in votes"),
    ("classic-vote-without-request", "missing_acknowledgement",
     "An acceptor invents a classic request.",
     "Classic votes acknowledge a sent coordinator request.",
     "negative-classic-vote-before-request",
     "\\E p \\in classicReq :\n         /\\ p.bal = b",
     "\\E p \\in ClassicRequestRecord :\n         /\\ p.bal = b"),
    ("learn-unchosen", "dropped_guard",
     "The learner announces an unchosen value.",
     "Learning requires a classic or fast quorum certificate.",
     "negative-learn-no-votes",
     "/\\ Chosen(v)\n    /\\ learned'",
     "/\\ TRUE\n    /\\ learned'"),
    ("omit-recovery-fairness", "weakened_fairness",
     "The coordinator may postpone an enabled recovery forever.",
     "Recovery actions are weakly fair.",
     "positive-edge-recovery",
     "WF_vars(Prepare(b)) /\\ WF_vars(Recover(b))",
     "WF_vars(Prepare(b))"),
]


def make_packages() -> None:
    oracle = ORACLE.read_text(encoding="utf-8")
    GOLDEN.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, GOLDEN / "Solution.tla")
    shutil.copy2(TASK / "public/small.cfg", GOLDEN / "Solution.cfg")
    write(GOLDEN / "submission.json", json.dumps({
        "schema_version": "1.0",
        "entry_module": "Solution",
        "configurations": ["Solution.cfg"],
        "mode": "tla",
        "auxiliary_files": [],
    }, indent=2) + "\n")

    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    MUTANTS.mkdir(parents=True)
    metadata = []
    for identifier, kind, description, assumption, witness_id, old, new in MUTATIONS:
        if old not in oracle:
            raise RuntimeError(f"mutation anchor missing: {identifier}")
        directory = MUTANTS / identifier
        directory.mkdir()
        write(directory / "Solution.tla", oracle.replace(old, new, 1))
        shutil.copy2(TASK / "public/small.cfg", directory / "Solution.cfg")
        write(directory / "submission.json", json.dumps({
            "schema_version": "1.0",
            "entry_module": "Solution",
            "configurations": ["Solution.cfg"],
            "mode": "tla",
            "auxiliary_files": [],
        }, indent=2) + "\n")
        metadata.append({
            "mutant_id": identifier,
            "kind": kind,
            "description": description,
            "changed_assumption": assumption,
            "distinguishing_witness": witness_id,
            "machine_distinguished": False,
            "audit_result_digest": None,
            "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "fast-paxos",
        "mutants": metadata,
    }, sort_keys=False))


def main() -> None:
    make_configs()
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "fast-paxos",
        "witnesses": positive + negative,
    }, sort_keys=False))
    make_checks()
    make_packages()
    print(f"generated {len(positive)} positive and {len(negative)} negative traces")
    print(f"generated {len(MUTATIONS)} mutants")
    print(f"oracle sha256:{hashlib.sha256(ORACLE.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
