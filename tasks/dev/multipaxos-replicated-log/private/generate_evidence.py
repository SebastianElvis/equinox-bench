#!/usr/bin/env python3
"""Generate configs, witnesses, goldens, and mutants for public MultiPaxos."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/multipaxos-replicated-log"
PRIVATE = TASK / "private"
ORACLE = TASK / "oracle/Solution.tla"
GOLDEN = ROOT / "examples/submissions/multipaxos-replicated-log/golden"
MUTANTS = ROOT / "curation/mutants/multipaxos-replicated-log"


def s(action: str, *args: str, **post: str) -> dict:
    return {"action": action, "arguments": list(args), "post": post}


def w(identifier: str, kind: str, description: str, steps: list[dict],
      config: str = "small") -> dict:
    return {
        "witness_id": identifier, "kind": kind, "description": description,
        "steps": steps, "config": config,
        "machine_validated": False, "audit_result_digest": None,
    }


OWNER = '[b \\in Ballot |-> IF b = 0 THEN l0 ELSE l1]'
P0 = s("Propose", "c0")
P1 = s("Propose", "c1")
S0 = s("Phase1a", "l0", "0", ballotOwner=OWNER)
R00 = s("Phase1b", "a0", "0")
R10 = s("Phase1b", "a1", "0")
R20 = s("Phase1b", "a2", "0")
ACT0 = s("Activate", "l0", "0")
Q10 = s("Phase2a", "l0", "0", "1",
        phase2a='phase2a \\cup {[leader |-> l0, bal |-> 0, slot |-> 1, cmd |-> c0]}')
Q20 = s("Phase2a", "l0", "0", "2",
        phase2a='phase2a \\cup {[leader |-> l0, bal |-> 0, slot |-> 2, cmd |-> c1]}')
V01 = s("Phase2b", "a0", "1")
V11 = s("Phase2b", "a1", "1")
V21 = s("Phase2b", "a2", "1")
V02 = s("Phase2b", "a0", "2")
V12 = s("Phase2b", "a1", "2")
L1 = s("Learn", "1")
L2 = s("Learn", "2")
APP = s("Apply")

prepared0 = [P0, P1, S0, R00, R10, ACT0]
slot1proposal = [*prepared0, Q10]
slot1partial = [*slot1proposal, V01]
slot1chosen = [*slot1partial, V11]
slot1learned = [*slot1chosen, L1]
slot1applied = [*slot1learned, APP]
two_proposals = [*slot1proposal, Q20]
two_chosen = [*two_proposals, V01, V11, V02, V12]
two_learned_out_of_order = [*two_chosen, L2, L1]
two_applied = [*two_learned_out_of_order, APP, APP]

S1 = s("Phase1a", "l1", "1")
recovery = [
    *slot1partial, S1, s("Phase1b", "a0", "1"),
    s("Phase1b", "a1", "1"), s("Activate", "l1", "1"),
]
recover_slot1 = [
    *recovery,
    s("Phase2a", "l1", "1", "1",
      phase2a='phase2a \\cup {[leader |-> l1, bal |-> 1, slot |-> 1, cmd |-> c0]}'),
]

independent_partial = [
    *two_proposals, V01, V12, S1,
    s("Phase1b", "a0", "1"), s("Phase1b", "a1", "1"),
    s("Activate", "l1", "1"),
]

positive = [
    w("positive-submit-first", "positive", "A client submits c0.", [P0]),
    w("positive-submit-two", "positive", "Two distinct commands are submitted.", [P0, P1]),
    w("positive-start-ballot", "positive", "The assigned leader starts ballot zero.", [P0, S0]),
    w("positive-first-report", "positive", "One acceptor reports every slot.", [P0, S0, R00]),
    w("positive-report-quorum", "positive", "A quorum completes phase one.", [P0, S0, R00, R10]),
    w("positive-activate", "positive", "The ballot becomes active once.", prepared0),
    w("positive-slot-one-proposal", "positive", "The active leader proposes slot one.", slot1proposal),
    w("positive-slot-two-proposal", "positive", "The same phase one serves slot two.", two_proposals),
    w("positive-first-vote", "positive", "One acceptor votes in slot one.", slot1partial),
    w("positive-slot-one-chosen", "positive", "A same-ballot quorum chooses slot one.", slot1chosen),
    w("positive-learn-slot-one", "positive", "The chosen first slot is learned.", slot1learned),
    w("positive-apply-slot-one", "positive", "The first learned slot is applied.", slot1applied),
    w("positive-third-acceptor-vote", "positive", "A third acceptor may vote.",
      [*slot1chosen, R20, V21]),
    w("positive-two-slots-chosen", "positive", "Two slots are chosen after one phase one.", two_chosen),
    w("positive-learn-slot-two-first", "positive", "Learning may occur out of order.", [*two_chosen, L2]),
    w("positive-learn-both", "positive", "Both chosen slots can be learned.", two_learned_out_of_order),
    w("positive-apply-both", "positive", "Application drains the contiguous prefix.", two_applied),
    w("positive-higher-ballot", "positive", "A later leader starts a higher ballot.", [*slot1partial, S1]),
    w("positive-recovery-reports", "positive", "The new phase one reports a partial prior vote.", recovery[:-1]),
    w("positive-recovery-active", "positive", "The recovered ballot activates.", recovery),
    w("positive-recover-slot-one", "positive", "The new leader carries c0 in slot one.", recover_slot1),
    w("positive-recover-independent-slots", "positive",
      "The new leader recovers c0 and c1 independently.",
      [*independent_partial,
       s("Phase2a", "l1", "1", "1",
         phase2a='phase2a \\cup {[leader |-> l1, bal |-> 1, slot |-> 1, cmd |-> c0]}'),
       s("Phase2a", "l1", "1", "2",
         phase2a='phase2a \\cup {[leader |-> l1, bal |-> 1, slot |-> 2, cmd |-> c1]}')]),
    w("positive-singleton-log", "positive",
      "A singleton quorum can choose, learn, and apply two slots.",
      [P0, P1,
       s("Phase1a", "l0", "0"),
       s("Phase1b", "a0", "0"), s("Activate", "l0", "0"),
       Q10, Q20, V01, V02, L2, L1, APP, APP], "edge"),
]

negative = [
    w("negative-repeat-submit", "negative", "A set-valued submit is not repeated.", [P0, P0]),
    w("negative-wrong-leader", "negative", "Only the assigned leader starts a ballot.",
      [P0, s("Phase1a", "l1", "0", ballotOwner=OWNER)]),
    w("negative-repeat-phase1a", "negative", "A leader-ballot start is unique.", [P0, S0, S0]),
    w("negative-report-before-start", "negative", "A report needs a phase-one request.", [R00]),
    w("negative-repeat-report", "negative", "A promise strictly raises the ballot.",
      [P0, S0, R00, R00]),
    w("negative-activate-one-report", "negative", "One report is not a majority.",
      [P0, S0, R00, ACT0]),
    w("negative-activate-before-start", "negative", "Activation needs a started ballot.",
      [s("Activate", "l0", "0")]),
    w("negative-phase2-before-active", "negative", "Phase two needs an active ballot.",
      [P0, S0, R00, R10, Q10]),
    w("negative-unsubmitted-command", "negative", "A fresh slot cannot use an unsubmitted command.",
      [P0, S0, R00, R10, ACT0,
       s("Phase2a", "l0", "0", "1",
         phase2a='phase2a \\cup {[leader |-> l0, bal |-> 0, slot |-> 1, cmd |-> c1]}')]),
    w("negative-repeat-slot-proposal", "negative", "A ballot has one proposal per slot.",
      [*slot1proposal, s("Phase2a", "l0", "0", "1")]),
    w("negative-wrong-phase2-leader", "negative", "Only the active owner proposes.",
      [*prepared0, s("Phase2a", "l1", "0", "1")]),
    w("negative-vote-before-proposal", "negative", "A vote needs a sent slot proposal.", [V01]),
    w("negative-vote-old-ballot", "negative", "A higher promise rejects an old proposal.",
      [*slot1proposal, S1, s("Phase1b", "a0", "1"), V01]),
    w("negative-repeat-vote", "negative", "An acceptor votes once per ballot and slot.",
      [*slot1partial, V01]),
    w("negative-learn-no-votes", "negative", "A proposal is not yet chosen.",
      [*slot1proposal, L1]),
    w("negative-learn-one-vote", "negative", "One vote is not a quorum.",
      [*slot1partial, L1]),
    w("negative-learn-wrong-slot", "negative", "A different slot is not chosen.",
      [*slot1chosen, L2]),
    w("negative-repeat-learn", "negative", "A learned slot is stable.",
      [*slot1learned, L1]),
    w("negative-apply-before-learn", "negative", "Application needs learned slot one.", [APP]),
    w("negative-apply-across-hole", "negative", "Learning slot two cannot cross slot-one gap.",
      [*two_chosen, L2, APP]),
    w("negative-recover-wrong-command", "negative",
      "Recovery must carry the highest reported command.",
      [*recovery,
       s("Phase2a", "l1", "1", "1",
         phase2a='phase2a \\cup {[leader |-> l1, bal |-> 1, slot |-> 1, cmd |-> c1]}')]),
    w("negative-cross-slot-recovery", "negative",
      "Slot one's recovered command cannot be copied into slot two.",
      [*independent_partial,
       s("Phase2a", "l1", "1", "2",
         phase2a='phase2a \\cup {[leader |-> l1, bal |-> 1, slot |-> 2, cmd |-> c0]}')]),
    w("negative-slot-out-of-range", "negative", "Only bounded slots are valid.",
      [P0, S0, R00, R10, ACT0, s("Phase2a", "l0", "0", "3")]),
    w("negative-acceptor-out-of-range", "negative", "Only declared acceptors vote.",
      [*slot1proposal, s("Phase2b", "a3", "1")]),
]


SMALL = """CONSTANT
  Acceptor = {a0, a1, a2}
  Leader = {l0, l1}
  Command = {c0, c1}
  Quorum = {{a0, a1}, {a0, a2}, {a1, a2}, {a0, a1, a2}}
  MaxBallot = 1
  MaxSlot = 2
  None = None
"""
MEDIUM = """CONSTANT
  Acceptor = {a0, a1}
  Leader = {l0, l1}
  Command = {c0, c1}
  Quorum = {{a0, a1}}
  MaxBallot = 2
  MaxSlot = 2
  None = None
"""
EDGE = """CONSTANT
  Acceptor = {a0}
  Leader = {l0}
  Command = {c0, c1}
  Quorum = {{a0}}
  MaxBallot = 1
  MaxSlot = 2
  None = None
"""


def cfg(constants: str, spec: str = "Spec",
        invariants: tuple[str, ...] = ("TypeOK", "HiddenSafety"),
        properties: tuple[str, ...] = (), constraint: str = "StateConstraint") -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}",
             f"CONSTRAINT {constraint}"]
    lines += [f"INVARIANT {x}" for x in invariants]
    lines += [f"PROPERTY {x}" for x in properties]
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def configs() -> None:
    for name, constants in (("small", SMALL), ("medium", MEDIUM), ("edge", EDGE)):
        write(TASK / f"public/{name}.cfg",
              cfg(constants, invariants=("TypeOK", "Safety"),
                  properties=("Liveness",)))
    write(PRIVATE / "success-small.cfg",
          cfg(SMALL, constraint="HiddenSmallBound"))
    write(PRIVATE / "success-medium.cfg",
          cfg(MEDIUM, constraint="HiddenMediumBound"))
    write(PRIVATE / "success-edge.cfg", cfg(EDGE))
    reaches = {
        "proposed": "NoProposed", "phase1a": "NoPhase1a",
        "reports": "NoReports", "active": "NoActive",
        "phase2a": "NoPhase2a", "votes": "NoVotes",
        "chosen": "NoChosen", "learned": "NoLearned",
        "applied": "NoApplied", "multi-slot": "NoMultiSlot",
        "recovery": "NoRecovery",
    }
    for name, invariant in reaches.items():
        constants = SMALL
        write(PRIVATE / f"reach-{name}.cfg",
              cfg(constants, invariants=(invariant,)))

    liveness = [
        ("candidate", "Spec", ("HiddenLiveness",)),
        ("required", "Spec", ("HiddenRequiredFairness",)),
        ("fair", "Spec", ("TopEventuallyStarted", "TopActivationProgress",
                           "TopProposalProgress", "TopVoteProgress",
                           "HiddenLiveness")),
        ("no-fair", "NoFairSpec", ("TopEventuallyStarted",)),
        ("no-promise", "NoPromiseFairSpec", ("TopActivationProgress",)),
        ("no-proposal", "NoProposalFairSpec", ("TopProposalProgress",)),
        ("no-vote", "NoVoteFairSpec", ("TopVoteProgress",)),
        ("no-learn", "NoLearnFairSpec", ("HiddenLiveness",)),
        ("no-apply", "NoApplyFairSpec", ("HiddenLiveness",)),
    ]
    for name, spec, properties in liveness:
        write(PRIVATE / f"liveness-{name}.cfg",
              cfg(EDGE, spec=spec, invariants=(), properties=properties))


def checks() -> None:
    out: list[dict] = []

    def add(identifier: str, gate: str, config: str, expected: str,
            description: str, timeout: int = 120) -> None:
        out.append({
            "id": identifier, "gate": gate, "module": "Check.tla",
            "config": config, "expected": expected,
            "timeout_seconds": timeout, "description": description,
        })

    add("execute-small", "execution", "success-small.cfg", "success",
        "Bounded two-slot scope exhausts.")
    add("execute-medium", "execution", "success-medium.cfg", "success",
        "A third ballot exhausts under the declared finite bound.", 600)
    add("execute-edge", "execution", "success-edge.cfg", "success",
        "Singleton quorum exhausts.")
    for name in ("proposed", "phase1a", "reports", "active", "phase2a",
                 "votes", "chosen", "learned", "applied", "multi-slot",
                 "recovery"):
        add(f"reach-{name}", "non_vacuity", f"reach-{name}.cfg",
            "invariant_violation", f"The {name} behavior is reachable.")
    add("positive-traces", "positive_inclusion", "success-small.cfg", "success",
        "Intended traces are included.")
    add("negative-traces", "negative_exclusion", "success-small.cfg", "success",
        "Near-miss traces are excluded.")
    add("bounded-inclusion", "under_specification", "success-small.cfg", "success",
        "The oracle trace basis is included.")
    add("bounded-exclusion", "over_specification", "success-small.cfg", "success",
        "Projected candidate states satisfy hidden MultiPaxos semantics.")
    add("hidden-safety", "safety", "success-small.cfg", "success",
        "Per-slot agreement and prefix application hold.")
    add("candidate-liveness", "liveness", "liveness-candidate.cfg", "success",
        "Candidate Spec learns choices and applies ready prefixes.")
    add("required-fairness", "liveness", "liveness-required.cfg", "success",
        "Candidate Spec entails the exact required weak fairness.")
    add("fully-fair", "liveness", "liveness-fair.cfg", "success",
        "The maximum ballot progresses under full fairness.")
    for name in ("no-fair", "no-promise", "no-proposal", "no-vote",
                 "no-learn", "no-apply"):
        add(f"missing-{name[3:] if name.startswith('no-') else name}",
            "liveness", f"liveness-{name}.cfg", "temporal_violation",
            f"The {name} controlled lasso violates progress.")
    add("robustness-medium", "robustness", "success-medium.cfg", "success",
        "A third ballot preserves the verdict.", 600)
    add("robustness-edge", "robustness", "success-edge.cfg", "success",
        "A singleton quorum preserves the verdict.")
    write(PRIVATE / "checks.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "multipaxos-replicated-log",
        "positive_trace_count": len(positive),
        "negative_trace_count": len(negative),
        "minimum_mutants": 12, "fairness_lasso_count": 9,
        "checks": out,
    }, sort_keys=False))
    cases = [
        ("candidate", "candidate-liveness", "candidate exact fairness", True),
        ("required", "required-fairness", "all declared actions weakly fair", True),
        ("fair", "fully-fair", "full nonfaulty maximum-ballot path", True),
        ("no-fair", "missing-fair", "all fairness omitted", False),
        ("no-promise", "missing-promise", "phase-one replies may stop", False),
        ("no-proposal", "missing-proposal", "phase-two proposals may stop", False),
        ("no-vote", "missing-vote", "phase-two votes may stop", False),
        ("no-learn", "missing-learn", "learning may stop", False),
        ("no-apply", "missing-apply", "application may stop", False),
    ]
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "multipaxos-replicated-log",
        "cases": [{
            "case_id": a, "check_id": b, "fairness_variant": c,
            "expected_liveness": d,
            "description": f"Controlled MultiPaxos lasso: {c}.",
        } for a, b, c, d in cases],
    }, sort_keys=False))


MUTATIONS = [
    ("wrong-leader-start", "dropped_guard",
     "Any leader starts any ballot.", "Ballots have unique leaders.",
     "negative-wrong-leader", "/\\ ballotOwner[b] = l", "/\\ TRUE"),
    ("weak-activation-quorum", "quorum_threshold",
     "One report activates a ballot.", "Activation needs a complete quorum.",
     "negative-activate-one-report",
     "\\E Q \\in Quorum : CompleteReports(Q, b)",
     "\\E Q \\in Quorum : \\E a \\in Q : \\A s \\in Slot : \\E r \\in reports : r.acc = a /\\ r.bal = b /\\ r.slot = s"),
    ("phase2-without-active", "dropped_guard",
     "Phase two skips ballot activation.", "Only active ballots propose.",
     "negative-phase2-before-active",
     "/\\ [leader |-> l, bal |-> b] \\in active", "/\\ TRUE"),
    ("duplicate-slot-proposal", "duplicate_message",
     "A ballot proposes twice in a slot.", "Each ballot-slot is conservative.",
     "negative-repeat-slot-proposal",
     "/\\ ~ \\E p \\in phase2a : p.bal = b /\\ p.slot = s", "/\\ TRUE"),
    ("ignore-prior-vote", "stale_epoch",
     "Recovery ignores prior votes.", "Recovery carries the highest prior vote.",
     "negative-recover-wrong-command",
     "ELSE \\E r \\in BallotReports(Q, b, s) :\n                 r.voteBal = highest /\\ r.voteCmd = c",
     "ELSE c \\in proposed"),
    ("cross-slot-recovery", "stale_epoch",
     "Recovery reads slot one for every slot.", "Every slot is recovered independently.",
     "negative-cross-slot-recovery",
     "ELSE \\E r \\in BallotReports(Q, b, s) :\n                 r.voteBal = highest /\\ r.voteCmd = c",
     "ELSE \\E r \\in BallotReports(Q, b, 1) :\n                 r.voteBal = highest /\\ r.voteCmd = c"),
    ("vote-old-ballot", "dropped_guard",
     "Acceptors vote below their promise.", "Votes match the current promise.",
     "negative-vote-old-ballot", "/\\ p.bal = maxBallot[a]", "/\\ p.bal <= maxBallot[a]"),
    ("duplicate-acceptor-vote", "duplicate_message",
     "An acceptor votes twice per ballot-slot.", "One acceptor has one vote per ballot-slot.",
     "negative-repeat-vote",
     "/\\ ~ \\E v \\in votes :\n              v.acc = a /\\ v.slot = s /\\ v.bal = p.bal",
     "/\\ TRUE"),
    ("weak-learn-quorum", "quorum_threshold",
     "One vote chooses a slot.", "Choice needs a quorum.",
     "negative-learn-one-vote",
     "\\A a \\in Q :\n        [acc |-> a, bal |-> b, slot |-> s, cmd |-> c] \\in votes",
     "\\E a \\in Q :\n        [acc |-> a, bal |-> b, slot |-> s, cmd |-> c] \\in votes"),
    ("apply-across-gap", "reordered_message",
     "Application skips to any learned slot.", "Application is a contiguous prefix.",
     "negative-apply-across-hole",
     "LET s == Len(applied) + 1", "LET s == CHOOSE x \\in Slot : learned[x] # None"),
    ("omit-learn-fairness", "weakened_fairness",
     "Learning may stop forever.", "Every enabled learning action is weakly fair.",
     "positive-learn-slot-one",
     "/\\ \\A s \\in Slot : WF_vars(Learn(s))", "/\\ TRUE"),
    ("omit-apply-fairness", "weakened_fairness",
     "Application may stop forever.", "Enabled prefix application is weakly fair.",
     "positive-apply-slot-one", "/\\ WF_vars(Apply)", "/\\ TRUE"),
]


def packages() -> None:
    oracle = ORACLE.read_text(encoding="utf-8")
    if GOLDEN.exists():
        shutil.rmtree(GOLDEN)
    GOLDEN.mkdir(parents=True)
    shutil.copy2(ORACLE, GOLDEN / "Solution.tla")
    shutil.copy2(TASK / "public/small.cfg", GOLDEN / "Solution.cfg")
    write(GOLDEN / "submission.json", json.dumps({
        "schema_version": "1.0", "entry_module": "Solution", "mode": "tla",
        "configurations": ["Solution.cfg"], "auxiliary_files": [],
    }, indent=2) + "\n")
    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    MUTANTS.mkdir(parents=True)
    meta = []
    for identifier, kind, description, assumption, witness, old, new in MUTATIONS:
        assert old in oracle, identifier
        directory = MUTANTS / identifier
        directory.mkdir()
        write(directory / "Solution.tla", oracle.replace(old, new, 1))
        shutil.copy2(TASK / "public/small.cfg", directory / "Solution.cfg")
        write(directory / "submission.json", json.dumps({
            "schema_version": "1.0", "entry_module": "Solution", "mode": "tla",
            "configurations": ["Solution.cfg"], "auxiliary_files": [],
        }, indent=2) + "\n")
        meta.append({
            "mutant_id": identifier, "kind": kind, "description": description,
            "changed_assumption": assumption, "distinguishing_witness": witness,
            "machine_distinguished": False, "audit_result_digest": None,
            "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "multipaxos-replicated-log",
        "mutants": meta,
    }, sort_keys=False))


def main() -> None:
    configs()
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "multipaxos-replicated-log",
        "witnesses": positive + negative,
    }, sort_keys=False))
    checks()
    packages()
    print(f"generated {len(positive)} positive, {len(negative)} negative, "
          f"and {len(MUTATIONS)} mutants")


if __name__ == "__main__":
    main()
