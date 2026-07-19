#!/usr/bin/env python3
"""Generate the public Paxos development task's configs and evidence corpus."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/paxos-single-decree"
PRIVATE = TASK / "private"
ORACLE = TASK / "oracle/Solution.tla"
GOLDEN = ROOT / "examples/submissions/paxos-single-decree/golden"
MUTANTS = ROOT / "curation/mutants/paxos-single-decree"


def step(action: str, *arguments: str, **post: str) -> dict:
    return {"action": action, "arguments": list(arguments), "post": post}


def witness(identifier: str, kind: str, description: str,
            steps: list[dict], config: str = "small") -> dict:
    return {
        "witness_id": identifier,
        "kind": kind,
        "description": description,
        "steps": steps,
        "config": config,
        "machine_validated": False,
        "audit_result_digest": None,
    }


P0 = step("Phase1a", "0")
P1 = step("Phase1a", "1")
P2 = step("Phase1a", "2")
A0 = step("Phase1b", "a0")
A1 = step("Phase1b", "a1")
A2 = step("Phase1b", "a2")
V0 = step("Phase2a", "0", acceptReq='acceptReq \\cup {[bal |-> 0, val |-> v0]}')
V1 = step("Phase2a", "0", acceptReq='acceptReq \\cup {[bal |-> 0, val |-> v1]}')
B0 = step("Phase2b", "a0")
B1 = step("Phase2b", "a1")
B2 = step("Phase2b", "a2")
L0 = step("Learn", "v0")
L1 = step("Learn", "v1")

promise0 = [P0, A0, A1]
proposal0 = [*promise0, V0]
partial0 = [*proposal0, B0]
chosen0 = [*partial0, B1]
learned0 = [*chosen0, L0]

# A higher ballot must carry v0 after a0 and a1 accepted it at ballot zero.
carry1 = [
    *chosen0, P1, A0, A1,
    step("Phase2a", "1",
         acceptReq='acceptReq \\cup {[bal |-> 1, val |-> v0]}'),
]

# At ballot two, the promise with the highest prior ballot is decisive.
highest_prior = [
    *partial0,
    P1, A1, A2,
    step("Phase2a", "1",
         acceptReq='acceptReq \\cup {[bal |-> 1, val |-> v1]}'),
    B1,
    P2, A0, A1,
]

positive = [
    witness("positive-prepare-zero", "positive",
            "A proposer may issue the first prepare.", [P0]),
    witness("positive-first-promise", "positive",
            "An acceptor promises a fresh ballot.", [P0, A0]),
    witness("positive-quorum-promises", "positive",
            "Two intersecting acceptors form a promise quorum.", promise0),
    witness("positive-first-value-zero", "positive",
            "With no prior votes, v0 may be proposed.", proposal0),
    witness("positive-first-value-one", "positive",
            "With no prior votes, v1 may be proposed.", [*promise0, V1]),
    witness("positive-one-acceptance", "positive",
            "One promised acceptor accepts the proposal.", partial0),
    witness("positive-quorum-acceptance", "positive",
            "A quorum accepts a single value.", chosen0),
    witness("positive-learn", "positive",
            "A chosen value may be learned.", learned0),
    witness("positive-third-acceptor", "positive",
            "The third acceptor may also accept a chosen proposal.",
            [*chosen0, B2]),
    witness("positive-other-quorum", "positive",
            "A different intersecting quorum may drive ballot zero.",
            [P0, A1, A2, V0, B1, B2]),
    witness("positive-higher-prepare", "positive",
            "A higher ballot can start after a decision.", [*chosen0, P1]),
    witness("positive-higher-promises", "positive",
            "Higher promises report the previously accepted vote.",
            [*chosen0, P1, A0, A1]),
    witness("positive-carry-value", "positive",
            "The higher proposal carries the chosen value.", carry1),
    witness("positive-carry-accept", "positive",
            "A carried value may be accepted at the higher ballot.",
            [*carry1, B0]),
    witness("positive-carry-chosen", "positive",
            "The same value may be chosen again at a higher ballot.",
            [*carry1, B0, B1]),
    witness("positive-learn-after-carry", "positive",
            "Learning may follow the higher-ballot choice.",
            [*carry1, B0, B1, L0]),
    witness("positive-promise-skips-ballot", "positive",
            "An acceptor may promise ballot two directly.", [P2, A0], "medium"),
    witness("positive-concurrent-prepares", "positive",
            "Several ballots may be in flight concurrently.", [P0, P1], "medium"),
    witness("positive-promise-higher-first", "positive",
            "A higher prepare can supersede an unhandled lower prepare.",
            [P0, P1, A0], "small"),
    witness("positive-highest-prior", "positive",
            "The largest reported prior ballot determines the next value.",
            [*highest_prior,
             step("Phase2a", "2",
                  acceptReq='acceptReq \\cup {[bal |-> 2, val |-> v1]}')],
            "medium"),
    witness("positive-singleton-complete", "positive",
            "The one-acceptor edge scope can choose and learn.",
            [P0, A0, V0, B0, L0], "edge"),
    witness("positive-singleton-higher", "positive",
            "The singleton scope also preserves a chosen value at ballot one.",
            [P0, A0, V0, B0, P1, A0,
             step("Phase2a", "1",
                  acceptReq='acceptReq \\cup {[bal |-> 1, val |-> v0]}'),
             B0], "edge"),
]

negative = [
    witness("negative-promise-before-prepare", "negative",
            "An acceptor cannot promise an unannounced ballot.", [A0]),
    witness("negative-repeat-prepare", "negative",
            "The same prepare message is not sent twice.", [P0, P0]),
    witness("negative-repeat-promise", "negative",
            "A promise must strictly raise the acceptor's ballot.",
            [P0, A0, A0]),
    witness("negative-lower-promise", "negative",
            "A lower prepare cannot supersede a higher promise.",
            [P0, P1,
             step("Phase1b", "a0",
                  maxPromised='[maxPromised EXCEPT ![a0] = 1]'),
             A0]),
    witness("negative-proposal-without-promises", "negative",
            "A proposal needs a complete promise quorum.", [P0, V0]),
    witness("negative-proposal-one-promise", "negative",
            "One promise is not a quorum in the three-acceptor scope.",
            [P0, A0, V0]),
    witness("negative-repeat-proposal", "negative",
            "There is at most one proposal per ballot.",
            [*proposal0, step("Phase2a", "0")]),
    witness("negative-accept-before-proposal", "negative",
            "An acceptor cannot accept an unsent proposal.", [B0]),
    witness("negative-accept-after-higher-promise", "negative",
            "A promise for ballot one rejects the old ballot-zero proposal.",
            [*proposal0, P1, A0, B0]),
    witness("negative-learn-before-accept", "negative",
            "Promises and a proposal alone do not choose a value.",
            [*proposal0, L0]),
    witness("negative-learn-one-acceptance", "negative",
            "One acceptance is not a quorum.", [*partial0, L0]),
    witness("negative-learn-wrong-value", "negative",
            "A learner cannot learn an unchosen value.", [*chosen0, L1]),
    witness("negative-repeat-learn", "negative",
            "The learned set is updated only once per value.",
            [*learned0, L0]),
    witness("negative-carry-wrong-value", "negative",
            "A higher quorum reporting v0 cannot propose v1.",
            [*chosen0, P1, A0, A1,
             step("Phase2a", "1",
                  acceptReq='acceptReq \\cup {[bal |-> 1, val |-> v1]}')]),
    witness("negative-nonhighest-prior", "negative",
            "A lower prior vote cannot override the highest prior ballot.",
            [*highest_prior,
             step("Phase2a", "2",
                  acceptReq='acceptReq \\cup {[bal |-> 2, val |-> v0]}')],
            "medium"),
    witness("negative-ballot-out-of-range", "negative",
            "A prepare outside the finite ballot scope is rejected.",
            [step("Phase1a", "2")]),
    witness("negative-value-out-of-domain", "negative",
            "The learner only accepts declared values.",
            [step("Learn", "v2")]),
    witness("negative-acceptor-out-of-domain", "negative",
            "Only declared acceptors can promise.",
            [P0, step("Phase1b", "a3")]),
    witness("negative-acceptor-accept-out-of-domain", "negative",
            "Only declared acceptors can accept.",
            [*proposal0, step("Phase2b", "a3")]),
    witness("negative-singleton-learn-no-accept", "negative",
            "Even a singleton quorum requires an acceptance.",
            [P0, A0, V0, L0], "edge"),
    witness("negative-singleton-wrong-carry", "negative",
            "The singleton higher ballot must carry its prior value.",
            [P0, A0, V0, B0, P1, A0,
             step("Phase2a", "1",
                  acceptReq='acceptReq \\cup {[bal |-> 1, val |-> v1]}')],
            "edge"),
    witness("negative-two-promises-different-ballots", "negative",
            "Promises from different ballots do not form one quorum.",
            [P0, P1,
             step("Phase1b", "a0",
                  maxPromised='[maxPromised EXCEPT ![a0] = 0]'),
             step("Phase1b", "a1",
                  maxPromised='[maxPromised EXCEPT ![a1] = 1]'),
             step("Phase2a", "1")]),
]


SMALL = """CONSTANT
  Acceptor = {a0, a1, a2}
  Value = {v0, v1}
  Quorum = {{a0, a1}, {a0, a2}, {a1, a2}, {a0, a1, a2}}
  MaxBallot = 1
  None = None
"""
MEDIUM = """CONSTANT
  Acceptor = {a0, a1, a2}
  Value = {v0, v1}
  Quorum = {{a0, a1}, {a0, a2}, {a1, a2}, {a0, a1, a2}}
  MaxBallot = 2
  None = None
"""
EDGE = """CONSTANT
  Acceptor = {a0}
  Value = {v0, v1}
  Quorum = {{a0}}
  MaxBallot = 1
  None = None
"""


def config(constants: str, *, spec: str = "Spec",
           invariants: tuple[str, ...] = ("TypeOK", "HiddenSafety"),
           properties: tuple[str, ...] = (),
           constraint: bool = True) -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}"]
    if constraint:
        lines.append("CONSTRAINT StateConstraint")
    for invariant in invariants:
        lines.append(f"INVARIANT {invariant}")
    for prop in properties:
        lines.append(f"PROPERTY {prop}")
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_configs() -> None:
    public = TASK / "public"
    write(public / "small.cfg",
          config(SMALL, invariants=("TypeOK", "Safety"), properties=("Liveness",)))
    write(public / "medium.cfg",
          config(MEDIUM, invariants=("TypeOK", "Safety"), properties=("Liveness",)))
    write(public / "edge.cfg",
          config(EDGE, invariants=("TypeOK", "Safety"), properties=("Liveness",)))

    write(PRIVATE / "success-small.cfg", config(SMALL))
    write(PRIVATE / "success-medium.cfg",
          config(MEDIUM).replace(
              "CONSTRAINT StateConstraint",
              "CONSTRAINT StateConstraint\nCONSTRAINT HiddenMediumBound"))
    write(PRIVATE / "success-edge.cfg", config(EDGE))
    reaches = {
        "prepare": "NoPrepare",
        "promise": "NoPromise",
        "proposal": "NoProposal",
        "accepted": "NoAccepted",
        "chosen": "NoChosen",
        "learned": "NoLearned",
        "carried": "NoCarriedProposal",
    }
    for name, invariant in reaches.items():
        constants = MEDIUM if name == "carried" else SMALL
        write(PRIVATE / f"reach-{name}.cfg",
              config(constants, invariants=(invariant,)))

    write(PRIVATE / "liveness-candidate.cfg",
          config(EDGE, invariants=(), properties=("HiddenLiveness",)))
    write(PRIVATE / "liveness-required.cfg",
          config(EDGE, invariants=(), properties=("HiddenRequiredFairness",)))
    write(PRIVATE / "liveness-fair.cfg",
          config(EDGE, spec="Spec", invariants=(),
                 properties=("TopPrepareEventually", "TopPrepareProgress",
                             "TopProposalProgress", "TopAcceptanceProgress",
                             "HiddenLiveness")))
    write(PRIVATE / "liveness-no-fair.cfg",
          config(EDGE, spec="NoFairSpec", invariants=(),
                 properties=("TopPrepareEventually",)))
    write(PRIVATE / "liveness-no-promise.cfg",
          config(EDGE, spec="NoPromiseFairSpec", invariants=(),
                 properties=("TopPrepareProgress",)))
    write(PRIVATE / "liveness-no-proposal.cfg",
          config(EDGE, spec="NoProposalFairSpec", invariants=(),
                 properties=("TopProposalProgress",)))
    write(PRIVATE / "liveness-no-accept.cfg",
          config(EDGE, spec="NoAcceptFairSpec", invariants=(),
                 properties=("TopAcceptanceProgress",)))
    write(PRIVATE / "liveness-no-learn.cfg",
          config(EDGE, spec="NoLearnFairSpec", invariants=(),
                 properties=("HiddenLiveness",)))


def make_checks() -> None:
    checks: list[dict] = []

    def add(identifier: str, gate: str, cfg: str, expected: str,
            description: str, timeout: int = 120) -> None:
        checks.append({
            "id": identifier, "gate": gate, "module": "Check.tla",
            "config": cfg, "expected": expected,
            "timeout_seconds": timeout, "description": description,
        })

    add("execute-small", "execution", "success-small.cfg", "success",
        "Three acceptors and two ballots exhaust.")
    add("execute-medium", "execution", "success-medium.cfg", "success",
        "A third ballot exhausts.", 600)
    add("execute-edge", "execution", "success-edge.cfg", "success",
        "A singleton quorum exhausts.")
    for name in ("prepare", "promise", "proposal", "accepted",
                 "chosen", "learned", "carried"):
        add(f"reach-{name}", "non_vacuity", f"reach-{name}.cfg",
            "invariant_violation", f"The {name} phase is reachable.")
    add("positive-traces", "positive_inclusion", "success-small.cfg",
        "success", "All intended trace witnesses are admitted.")
    add("negative-traces", "negative_exclusion", "success-small.cfg",
        "success", "All near-miss trace witnesses are excluded.")
    add("bounded-inclusion", "under_specification", "success-small.cfg",
        "success", "The oracle bounded basis is included.")
    add("bounded-exclusion", "over_specification", "success-small.cfg",
        "success", "Projected candidate states obey the hidden model.")
    add("hidden-safety", "safety", "success-small.cfg", "success",
        "Agreement, vote consistency, and safe-value selection hold.")
    add("candidate-liveness", "liveness", "liveness-candidate.cfg", "success",
        "A chosen value is eventually learned under candidate fairness.")
    add("required-fairness", "liveness", "liveness-required.cfg", "success",
        "The candidate entails every required per-action weak fairness formula.")
    add("fully-fair", "liveness", "liveness-fair.cfg", "success",
        "All protocol phases progress under full weak fairness.")
    add("missing-all-fairness", "liveness", "liveness-no-fair.cfg",
        "temporal_violation", "Without fairness even prepare may never occur.")
    add("missing-promise", "liveness", "liveness-no-promise.cfg",
        "temporal_violation", "Without promise fairness a prepare may stall.")
    add("missing-proposal", "liveness", "liveness-no-proposal.cfg",
        "temporal_violation", "Without proposal fairness promises may stall.")
    add("missing-accept", "liveness", "liveness-no-accept.cfg",
        "temporal_violation", "Without accept fairness a proposal may stall.")
    add("missing-learn", "liveness", "liveness-no-learn.cfg",
        "temporal_violation", "Without learner fairness a choice may remain unknown.")
    add("robustness-medium", "robustness", "success-medium.cfg", "success",
        "The third ballot preserves the verdict.", 120)
    add("robustness-edge", "robustness", "success-edge.cfg", "success",
        "The singleton quorum preserves the verdict.")
    payload = {
        "schema_version": "1.0",
        "task_id": "paxos-single-decree",
        "positive_trace_count": len(positive),
        "negative_trace_count": len(negative),
        "minimum_mutants": 12,
        "fairness_lasso_count": 8,
        "checks": checks,
    }
    write(PRIVATE / "checks.yaml", yaml.safe_dump(payload, sort_keys=False))
    cases = [
        ("candidate-spec", "candidate-liveness", "candidate exact fairness", True),
        ("required-fairness", "required-fairness", "all public actions weakly fair", True),
        ("fully-fair", "fully-fair", "all phase actions weakly fair", True),
        ("missing-all-fairness", "missing-all-fairness", "no fairness", False),
        ("missing-promise", "missing-promise", "promise fairness omitted", False),
        ("missing-proposal", "missing-proposal", "proposal fairness omitted", False),
        ("missing-accept", "missing-accept", "accept fairness omitted", False),
        ("missing-learn", "missing-learn", "learner fairness omitted", False),
    ]
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "paxos-single-decree",
        "cases": [{
            "case_id": cid, "check_id": check, "fairness_variant": variant,
            "expected_liveness": expected,
            "description": f"Controlled Paxos lasso: {variant}.",
        } for cid, check, variant, expected in cases],
    }, sort_keys=False))


MUTATIONS = [
    ("weak-phase1-quorum", "quorum_threshold",
     "One promise is treated as a quorum.",
     "A proposer collects a promise from every member of a quorum.",
     "negative-proposal-one-promise",
     "\\A a \\in Q : \\E m \\in BallotPromises(Q, b) : m.acc = a",
     "\\E a \\in Q : \\E m \\in BallotPromises(Q, b) : m.acc = a"),
    ("ignore-prior-vote", "stale_epoch",
     "A proposer ignores every reported prior vote.",
     "A higher ballot carries the safe prior value.",
     "negative-carry-wrong-value",
     "\\/ \\E m \\in prior :\n               /\\ m.prevVal = v\n               /\\ \\A mm \\in prior : m.prevBal >= mm.prevBal",
     "\\/ TRUE"),
    ("choose-nonhighest-prior", "stale_epoch",
     "Any reported prior vote may determine the value.",
     "The highest prior ballot determines the safe value.",
     "negative-nonhighest-prior",
     "/\\ \\A mm \\in prior : m.prevBal >= mm.prevBal",
     "/\\ TRUE"),
    ("accept-unsent-proposal", "missing_acknowledgement",
     "An acceptor may invent a proposal.",
     "Only a sent proposal can be accepted.",
     "negative-accept-before-proposal",
     "\\E p \\in acceptReq :", "\\E p \\in ProposalRecord :"),
    ("accept-below-promise", "dropped_guard",
     "An acceptor accepts a ballot below its promise.",
     "Acceptance respects the maximum promised ballot.",
     "negative-accept-after-higher-promise",
     "/\\ p.bal >= maxPromised[a]", "/\\ TRUE"),
    ("accept-does-not-raise-promise", "stale_epoch",
     "Acceptance leaves the promised ballot stale.",
     "Acceptance raises the promise to the accepted ballot.",
     "positive-one-acceptance",
     "maxPromised' = [maxPromised EXCEPT ![a] = p.bal]",
     "maxPromised' = maxPromised"),
    ("promise-forgets-prior", "stale_epoch",
     "Promises always report that no prior vote exists.",
     "Promises snapshot the acceptor's persisted prior vote.",
     "positive-carry-value",
     "prevBal |-> acceptedBallot[a],\n                  prevVal |-> acceptedValue[a]",
     "prevBal |-> -1,\n                  prevVal |-> None"),
    ("weak-learn-quorum", "quorum_threshold",
     "One acceptance is considered chosen.",
     "Learning requires acceptance by a quorum.",
     "negative-learn-one-acceptance",
     "\\A a \\in Q :\n        [acc |-> a, bal |-> b, val |-> v] \\in accepted",
     "\\E a \\in Q :\n        [acc |-> a, bal |-> b, val |-> v] \\in accepted"),
    ("learn-unchosen", "dropped_guard",
     "A learner may announce an unchosen value.",
     "Only a chosen value may be learned.",
     "negative-learn-before-accept",
     "/\\ Chosen(v)\n    /\\ learned'", "/\\ TRUE\n    /\\ learned'"),
    ("reject-equal-ballot-accept", "stale_epoch",
     "An acceptor rejects the normal equal-ballot acceptance.",
     "Acceptance permits a ballot equal to the current promise.",
     "positive-one-acceptance",
     "/\\ p.bal >= maxPromised[a]", "/\\ p.bal > maxPromised[a]"),
    ("omit-promise-fairness", "weakened_fairness",
     "Promise actions need not progress.",
     "Every continuously enabled promise action is weakly fair.",
     "positive-quorum-promises",
     "/\\ \\A a \\in Acceptor : WF_vars(Phase1b(a))",
     "/\\ TRUE"),
    ("omit-learn-fairness", "weakened_fairness",
     "Learner actions need not progress.",
     "Every continuously enabled learner action is weakly fair.",
     "positive-learn",
     "/\\ \\A v \\in Value : WF_vars(Learn(v))",
     "/\\ TRUE"),
]


def make_packages() -> None:
    oracle = ORACLE.read_text(encoding="utf-8")
    if GOLDEN.exists():
        shutil.rmtree(GOLDEN)
    GOLDEN.mkdir(parents=True)
    shutil.copy2(ORACLE, GOLDEN / "Solution.tla")
    shutil.copy2(TASK / "public/small.cfg", GOLDEN / "Solution.cfg")
    write(GOLDEN / "submission.json", json.dumps({
        "schema_version": "1.0", "entry_module": "Solution",
        "configurations": ["Solution.cfg"], "mode": "tla",
        "auxiliary_files": [],
    }, indent=2) + "\n")

    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    MUTANTS.mkdir(parents=True)
    metadata = []
    for identifier, kind, description, assumption, witness_id, old, new in MUTATIONS:
        assert old in oracle, identifier
        mutated = oracle.replace(old, new, 1)
        directory = MUTANTS / identifier
        directory.mkdir()
        write(directory / "Solution.tla", mutated)
        shutil.copy2(TASK / "public/small.cfg", directory / "Solution.cfg")
        write(directory / "submission.json", json.dumps({
            "schema_version": "1.0", "entry_module": "Solution",
            "configurations": ["Solution.cfg"], "mode": "tla",
            "auxiliary_files": [],
        }, indent=2) + "\n")
        metadata.append({
            "mutant_id": identifier, "kind": kind,
            "description": description, "changed_assumption": assumption,
            "distinguishing_witness": witness_id,
            "machine_distinguished": False,
            "audit_result_digest": None, "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "paxos-single-decree",
        "mutants": metadata,
    }, sort_keys=False))


def main() -> None:
    make_configs()
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "paxos-single-decree",
        "witnesses": positive + negative,
    }, sort_keys=False))
    make_checks()
    make_packages()
    digest = hashlib.sha256(ORACLE.read_bytes()).hexdigest()
    print(f"generated {len(positive)} positive and {len(negative)} negative traces")
    print(f"generated {len(MUTATIONS)} mutants")
    print(f"oracle sha256:{digest}")


if __name__ == "__main__":
    main()
