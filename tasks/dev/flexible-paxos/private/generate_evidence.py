#!/usr/bin/env python3
"""Generate auditable witnesses, configs, goldens, and Flexible Paxos mutants."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/flexible-paxos"
PRIVATE = TASK / "private"
ORACLE = TASK / "oracle/Solution.tla"
GOLDEN = ROOT / "examples/submissions/flexible-paxos/golden"
MUTANTS = ROOT / "curation/mutants/flexible-paxos"


def s(action: str, *args: str, **post: str) -> dict:
    return {"action": action, "arguments": list(args), "post": post}


def w(identifier: str, kind: str, description: str, steps: list[dict],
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


P0 = s("Propose", "v0")
P1 = s("Propose", "v1")
B0 = s("Prepare", "0")
B1 = s("Prepare", "1")
M00 = s("Promise", "a0", "0")
M10 = s("Promise", "a1", "0")
M01 = s("Promise", "a0", "1")
M11 = s("Promise", "a1", "1")
R00 = s("AcceptRequest", "0",
        acceptReq='acceptReq \\cup {[bal |-> 0, val |-> v0]}')
R01 = s("AcceptRequest", "0",
        acceptReq='acceptReq \\cup {[bal |-> 0, val |-> v1]}')
R10 = s("AcceptRequest", "1",
        acceptReq='acceptReq \\cup {[bal |-> 1, val |-> v0]}')
R11 = s("AcceptRequest", "1",
        acceptReq='acceptReq \\cup {[bal |-> 1, val |-> v1]}')
A00 = s("Accept", "a0", "0")
A10 = s("Accept", "a1", "0")
A20 = s("Accept", "a2", "0")
A01 = s("Accept", "a0", "1")
A11 = s("Accept", "a1", "1")
L0 = s("Learn", "v0")
L1 = s("Learn", "v1")

base0 = [P0, B0, M00, R00]
chosen0 = [*base0, A00, A10]
recovery0 = [*chosen0, B1, M01, R10]
free1 = [P0, P1, B1, M11, R11]

positive = [
    w("positive-propose-v0", "positive", "A client submits v0.", [P0]),
    w("positive-propose-both", "positive", "Two distinct client values are submitted.", [P0, P1]),
    w("positive-prepare-zero", "positive", "Ballot zero phase one starts.", [P0, B0]),
    w("positive-first-promise", "positive", "One legal singleton phase-one quorum reports.", [P0, B0, M00]),
    w("positive-free-request-v0", "positive", "No prior vote permits submitted v0.", base0),
    w("positive-free-request-v1", "positive", "No prior vote also permits submitted v1.", [P0, P1, B0, M00, R01]),
    w("positive-first-vote", "positive", "One acceptor votes for the request.", [*base0, A00]),
    w("positive-phase2-choice", "positive", "A supplied phase-two quorum chooses v0.", chosen0),
    w("positive-third-vote", "positive", "A non-minimal phase-two quorum may vote.", [*chosen0, A20]),
    w("positive-learn", "positive", "A chosen value is learned.", [*chosen0, L0]),
    w("positive-late-prepare", "positive", "A higher ballot starts after a choice.", [*chosen0, B1]),
    w("positive-recovery-promise", "positive", "The intersecting acceptor reports its prior vote.", [*chosen0, B1, M01]),
    w("positive-recovery-request", "positive", "The later ballot carries the prior choice.", recovery0),
    w("positive-recovery-vote", "positive", "The carried value receives a later vote.", [*recovery0, A01]),
    w("positive-recovery-choice", "positive", "The carried value can be chosen again.", [*recovery0, A01, A11]),
    w("positive-recovery-learn", "positive", "The recovered value is learned.", [*recovery0, A01, A11, L0]),
    w("positive-disjoint-phase1", "positive",
      "Internally disjoint phase-one quorums may serve successive ballots.",
      [*chosen0, B1, M11, R10]),
    w("positive-free-other-phase1", "positive",
      "A disjoint phase-one quorum with no prior vote may choose freely before any decision.",
      free1),
    w("positive-promise-extra", "positive", "Reports may arrive beyond the selected quorum.",
      [P0, B0, M00, M10, R00]),
    w("positive-vote-before-promise", "positive",
      "An acceptor that did not join phase one can vote at the ballot.",
      [*base0, A10]),
    w("positive-medium-phase2-a0", "positive",
      "A singleton member of an internally disjoint phase-two family chooses.",
      [P0, B0, M00, M10, R00, A00, L0], "medium"),
    w("positive-medium-phase2-a1", "positive",
      "The other disjoint singleton phase-two quorum may choose.",
      [P0, B0, M00, M10, R00, A10, L0], "medium"),
    w("positive-medium-third-ballot", "positive",
      "A third ballot recovers the previous singleton decision.",
      [P0, B0, M00, M10, R00, A00,
       s("Prepare", "2"), s("Promise", "a0", "2"),
       s("Promise", "a1", "2"),
       s("AcceptRequest", "2",
         acceptReq='acceptReq \\cup {[bal |-> 2, val |-> v0]}')], "medium"),
    w("positive-edge-complete", "positive",
      "A singleton scope completes all phases and learns.",
      [P0, B0, M00, R00, A00, L0], "edge"),
]

negative = [
    w("negative-repeat-propose", "negative", "Submission is set insertion once.", [P0, P0]),
    w("negative-prepare-out-of-range", "negative", "Ballots stay in the finite scope.", [s("Prepare", "2")]),
    w("negative-repeat-prepare", "negative", "A phase-one request is sent once.", [B0, B0]),
    w("negative-promise-before-prepare", "negative", "A promise needs a prepare.", [M00]),
    w("negative-repeat-promise", "negative", "A promise strictly raises the ballot.", [B0, M00, M00]),
    w("negative-lower-promise", "negative", "A lower ballot is fenced after a higher promise.", [B1, M01, B0, M00]),
    w("negative-request-no-proposal", "negative", "A coordinator cannot invent a value.", [B0, M00, R00]),
    w("negative-request-before-promise", "negative", "A request needs a complete phase-one quorum.", [P0, B0, R00]),
    w("negative-request-wrong-member", "negative",
      "A report outside every complete phase-one quorum is insufficient.",
      [P0, B0, s("Promise", "a2", "0"), R00]),
    w("negative-repeat-request", "negative", "One accept request is sent per ballot.", [*base0, R00]),
    w("negative-second-request-value", "negative", "A ballot cannot request two values.", [P0, P1, B0, M00, R00, R01]),
    w("negative-accept-before-request", "negative", "Acceptance needs a request.", [A00]),
    w("negative-accept-out-of-range", "negative", "Only declared acceptors vote.", [*base0, s("Accept", "a3", "0")]),
    w("negative-repeat-accept", "negative", "An acceptor votes once per ballot.", [*base0, A00, A00]),
    w("negative-old-accept-after-promise", "negative", "A higher promise fences an old request.",
      [*base0, B1, M01, A00]),
    w("negative-learn-no-votes", "negative", "A request alone is not chosen.", [*base0, L0]),
    w("negative-learn-phase2-minority", "negative", "One vote is short of the small phase-two quorum.",
      [*base0, A00, L0]),
    w("negative-learn-wrong-value", "negative", "A certificate justifies only its value.",
      [*chosen0, P1, L1]),
    w("negative-mix-ballots-to-learn", "negative", "Votes from different ballots do not combine.",
      [*base0, A00, B1, M11, R10, A11, L0]),
    w("negative-wrong-recovery-value", "negative",
      "Recovery cannot overwrite the highest reported prior vote.",
      [*chosen0, P1, B1, M01, R11]),
    w("negative-unproposed-recovery-value", "negative",
      "Even recovery values must have been submitted.",
      [*chosen0, B1, M01, R11]),
    w("negative-repeat-learn", "negative", "Learning records a value once.", [*chosen0, L0, L0]),
    w("negative-medium-one-promise", "negative",
      "A proper medium phase-one quorum needs both members.",
      [P0, B0, M00, R00], "medium"),
    w("negative-edge-wrong-recovery", "negative",
      "The singleton intersection still forces the prior value.",
      [P0, B0, M00, R00, A00, P1, B1, M01, R11], "edge"),
]


SMALL = """CONSTANT
  Acceptor = {a0, a1, a2}
  Value = {v0, v1}
  Phase1Quorum = {{a0}, {a1}}
  Phase2Quorum = {{a0, a1}, {a0, a1, a2}}
  MaxBallot = 1
  None = None
"""
MEDIUM = """CONSTANT
  Acceptor = {a0, a1, a2}
  Value = {v0, v1}
  Phase1Quorum = {{a0, a1}, {a0, a1, a2}}
  Phase2Quorum = {{a0}, {a1}}
  MaxBallot = 2
  None = None
"""
EDGE = """CONSTANT
  Acceptor = {a0}
  Value = {v0, v1}
  Phase1Quorum = {{a0}}
  Phase2Quorum = {{a0}}
  MaxBallot = 1
  None = None
"""


def cfg(constants: str, spec: str = "Spec",
        invariants: tuple[str, ...] = ("HiddenSafety",),
        properties: tuple[str, ...] = ()) -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}",
             "CONSTRAINT StateConstraint", "CHECK_DEADLOCK FALSE"]
    lines += [f"INVARIANT {x}" for x in invariants]
    lines += [f"PROPERTY {x}" for x in properties]
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_configs() -> None:
    reaches = {
        "proposed": "NoProposed", "prepare": "NoPrepare",
        "promises": "NoPromises", "requests": "NoRequests",
        "votes": "NoVotes", "chosen": "NoChosen",
        "learned": "NoLearned", "recovery": "NoRecovery",
    }
    for name, invariant in reaches.items():
        write(PRIVATE / f"reach-{name}.cfg",
              cfg(SMALL, invariants=(invariant,)))
    liveness = [
        ("candidate", "Spec", ("HiddenLiveness",)),
        ("required", "Spec", ("HiddenRequiredFairness",)),
        ("fair", "Spec", ("PrepareProgress", "PromiseProgress",
                          "RequestProgress", "AcceptProgress",
                          "HiddenLiveness")),
        ("no-fair", "NoFairSpec", ("PrepareProgress",)),
        ("no-promise", "NoPromiseFairSpec", ("PromiseProgress",)),
        ("no-request", "NoRequestFairSpec", ("RequestProgress",)),
        ("no-accept", "NoAcceptFairSpec", ("AcceptProgress",)),
        ("no-learn", "NoLearnFairSpec", ("HiddenLiveness",)),
    ]
    for name, spec, properties in liveness:
        write(PRIVATE / f"liveness-{name}.cfg",
              cfg(EDGE, spec=spec, invariants=(), properties=properties))


def make_traces() -> None:
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "flexible-paxos",
        "witnesses": positive + negative,
    }, sort_keys=False, width=120))
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "flexible-paxos",
        "cases": [
            {"case_id": "no-fair", "omitted": "all action fairness",
             "expected": "prepare may stutter forever"},
            {"case_id": "no-promise", "omitted": "Promise",
             "expected": "phase one may remain incomplete"},
            {"case_id": "no-request", "omitted": "AcceptRequest",
             "expected": "phase two may not begin"},
            {"case_id": "no-accept", "omitted": "Accept",
             "expected": "a request may remain unchosen"},
            {"case_id": "no-learn", "omitted": "Learn",
             "expected": "a chosen value may remain unlearned"},
        ],
    }, sort_keys=False, width=120))


MANIFEST = json.dumps({
    "schema_version": "1.0",
    "entry_module": "Solution",
    "mode": "tla",
    "configurations": ["Solution.cfg"],
    "auxiliary_files": [],
}, indent=2) + "\n"


def make_goldens() -> None:
    GOLDEN.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, GOLDEN / "Solution.tla")
    shutil.copy2(TASK / "public/small.cfg", GOLDEN / "Solution.cfg")
    write(GOLDEN / "submission.json", MANIFEST)
    private_oracle = PRIVATE / "oracle"
    private_oracle.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, private_oracle / "Solution.tla")


def replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise RuntimeError(f"expected exactly one replacement, found {source.count(old)}: {old!r}")
    return source.replace(old, new)


def make_mutants() -> None:
    source = ORACLE.read_text(encoding="utf-8")
    transformations = {
        "promise-not-strict": (
            "    /\\ b > maxPromised[a]\n",
            "    /\\ b >= maxPromised[a]\n",
        ),
        "accept-old-ballot": (
            "         /\\ b >= maxPromised[a]\n",
            "         /\\ TRUE \\* MUTANT ignores ballot fencing\n",
        ),
        "duplicate-acceptor-vote": (
            "         /\\ ~ \\E m \\in votes : m.acc = a /\\ m.bal = b\n",
            "         /\\ TRUE \\* MUTANT permits repeated same-ballot acceptance\n",
        ),
        "request-with-partial-phase1": (
            "    /\\ \\A a \\in Q :\n         \\E m \\in BallotPromises(Q, b) : m.acc = a\n",
            "    /\\ \\E a \\in Q :\n         \\E m \\in BallotPromises(Q, b) : m.acc = a\n",
        ),
        "ignore-prior-vote": (
            "    /\\ LET h == HighestReported(Q, b)\n       IN \\/ h = -1\n          \\/ \\E m \\in BallotPromises(Q, b) :\n               m.prevBal = h /\\ m.prevVal = v\n",
            "    /\\ TRUE \\* MUTANT ignores the maximum reported prior vote\n",
        ),
        "choose-lowest-prior": (
            "HighestReported(Q, b) ==\n    SetMax({m.prevBal : m \\in BallotPromises(Q, b)})\n",
            "HighestReported(Q, b) ==\n    IF BallotPromises(Q, b) = {} THEN -1\n    ELSE CHOOSE h \\in {m.prevBal : m \\in BallotPromises(Q, b)} :\n           \\A x \\in {m.prevBal : m \\in BallotPromises(Q, b)} : h <= x\n",
        ),
        "mix-promise-ballots": (
            "BallotPromises(Q, b) ==\n    {m \\in promises : m.acc \\in Q /\\ m.bal = b}\n",
            "BallotPromises(Q, b) ==\n    {m \\in promises : m.acc \\in Q} \\* MUTANT mixes phase-one ballots\n",
        ),
        "duplicate-request": (
            "    /\\ ~ \\E p \\in acceptReq : p.bal = b\n",
            "    /\\ TRUE \\* MUTANT permits multiple requests in one ballot\n",
        ),
        "weak-learn-quorum": (
            "    \\E Q \\in Phase2Quorum :\n      \\A a \\in Q :\n        [acc |-> a, bal |-> b, val |-> v] \\in votes\n",
            "    \\E Q \\in Phase2Quorum, a \\in Acceptor :\n      /\\ a \\in Q\n      /\\ [acc |-> a, bal |-> b, val |-> v] \\in votes\n",
        ),
        "combine-ballots-to-learn": (
            "        [acc |-> a, bal |-> b, val |-> v] \\in votes\n",
            "        \\E bb \\in Ballot : [acc |-> a, bal |-> bb, val |-> v] \\in votes\n",
        ),
        "allow-unproposed-request": (
            "    /\\ v \\in proposed\n",
            "    /\\ v \\in Value \\* MUTANT may invent a value\n",
        ),
        "omit-request-fairness": (
            "         WF_vars(Prepare(b)) /\\ WF_vars(AcceptRequest(b))\n",
            "         WF_vars(Prepare(b))\n",
        ),
        "omit-learn-fairness": (
            "    /\\ \\A v \\in Value : WF_vars(Propose(v)) /\\ WF_vars(Learn(v))\n",
            "    /\\ \\A v \\in Value : WF_vars(Propose(v))\n",
        ),
    }
    metadata = []
    witness_map = {
        "promise-not-strict": "negative-repeat-promise",
        "accept-old-ballot": "negative-old-accept-after-promise",
        "duplicate-acceptor-vote": "negative-repeat-accept",
        "request-with-partial-phase1": "negative-medium-one-promise",
        "ignore-prior-vote": "negative-wrong-recovery-value",
        "choose-lowest-prior": "negative-wrong-recovery-value",
        "mix-promise-ballots": "negative-request-before-promise",
        "duplicate-request": "negative-second-request-value",
        "weak-learn-quorum": "negative-learn-phase2-minority",
        "combine-ballots-to-learn": "negative-mix-ballots-to-learn",
        "allow-unproposed-request": "negative-request-no-proposal",
        "omit-request-fairness": "liveness-no-request",
        "omit-learn-fairness": "liveness-no-learn",
    }
    kind_map = {
        "promise-not-strict": "stale_epoch",
        "accept-old-ballot": "stale_epoch",
        "duplicate-acceptor-vote": "duplicate_message",
        "request-with-partial-phase1": "quorum_threshold",
        "ignore-prior-vote": "omitted_recovery_state",
        "choose-lowest-prior": "omitted_recovery_state",
        "mix-promise-ballots": "reordered_message",
        "duplicate-request": "duplicate_message",
        "weak-learn-quorum": "quorum_threshold",
        "combine-ballots-to-learn": "reordered_message",
        "allow-unproposed-request": "dropped_guard",
        "omit-request-fairness": "weakened_fairness",
        "omit-learn-fairness": "weakened_fairness",
    }
    for identifier, (old, new) in transformations.items():
        target = MUTANTS / identifier
        target.mkdir(parents=True, exist_ok=True)
        write(target / "Solution.tla", replace_once(source, old, new))
        shutil.copy2(TASK / "public/small.cfg", target / "Solution.cfg")
        write(target / "submission.json", MANIFEST)
        metadata.append({
            "mutant_id": identifier,
            "kind": kind_map[identifier],
            "description": identifier.replace("-", " "),
            "changed_assumption": identifier.replace("-", " "),
            "distinguishing_witness": witness_map[identifier],
            "machine_distinguished": False,
            "audit_result_digest": None,
            "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0",
        "task_id": "flexible-paxos",
        "mutants": metadata,
    }, sort_keys=False, width=120))


if __name__ == "__main__":
    make_configs()
    make_traces()
    make_goldens()
    make_mutants()
