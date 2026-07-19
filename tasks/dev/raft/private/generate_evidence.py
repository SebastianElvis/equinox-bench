#!/usr/bin/env python3
"""Generate Raft configs, traces, goldens, and executable semantic mutants."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/raft"
PRIVATE = TASK / "private"
ORACLE = TASK / "oracle/Solution.tla"
GOLDEN = ROOT / "examples/submissions/raft/golden"
MUTANTS = ROOT / "curation/mutants/raft"


def s(action: str, *args: str, **post: str) -> dict:
    return {"action": action, "arguments": list(args), "post": post}


def w(identifier: str, kind: str, description: str, steps: list[dict],
      config: str = "small") -> dict:
    return {
        "witness_id": identifier, "kind": kind, "description": description,
        "steps": steps, "config": config,
        "machine_validated": False, "audit_result_digest": None,
    }


E0 = s("StartElection", "n0")
V10 = s("GrantVote", "n1", "n0", "1")
L0 = s("BecomeLeader", "n0", "1")
P0 = s("Propose", "c0")
AL0 = s("AppendLocal", "n0", "c0")
S01 = s("SendAppend", "n0", "n1", "1")
H10 = s("HandleAppend", "n1", "n0", "1", "1")
C01 = s("Commit", "n0", "1")
AP0 = s("Apply", "n0")
AP1 = s("Apply", "n1")
CR1 = s("Crash", "n1")
RC1 = s("Recover", "n1")

leader0 = [E0, V10, L0]
local0 = [*leader0, P0, AL0]
replicated0 = [*local0, S01, H10]
committed0 = [*replicated0, C01]
follower_commit = [*committed0, S01, H10]

conflict_medium = [
    E0, V10, L0, P0, AL0,
    s("StartElection", "n1"),
    s("GrantVote", "n2", "n1", "2"),
    s("BecomeLeader", "n1", "2"),
    s("Propose", "c1"),
    s("AppendLocal", "n1", "c1"),
    s("SendAppend", "n1", "n0", "1"),
]

edge_old = [E0, L0, P0, AL0, s("Crash", "n0"), s("Recover", "n0"),
            s("StartElection", "n0"), s("BecomeLeader", "n0", "2"),
            s("Propose", "c1"), s("AppendLocal", "n0", "c1")]

positive = [
    w("positive-start-election", "positive", "A follower starts a higher term.", [E0]),
    w("positive-grant-up-to-date", "positive", "An empty voter grants an up-to-date candidate.", [E0, V10]),
    w("positive-become-leader", "positive", "A quorum elects one leader.", leader0),
    w("positive-propose", "positive", "A client submits a command.", [*leader0, P0]),
    w("positive-leader-append", "positive", "The leader appends in its current term.", local0),
    w("positive-send-append", "positive", "A leader sends a prefix-linked entry.", [*local0, S01]),
    w("positive-handle-append", "positive", "A matching follower appends and acknowledges.", replicated0),
    w("positive-quorum-commit", "positive", "The current-term entry commits on a quorum.", committed0),
    w("positive-leader-apply", "positive", "The leader applies its committed entry.", [*committed0, AP0]),
    w("positive-send-commit-index", "positive", "A later request carries the leader commit index.", [*committed0, S01]),
    w("positive-follower-learns-commit", "positive", "The follower advances commit knowledge.", follower_commit),
    w("positive-follower-apply", "positive", "The follower applies the same committed command.", [*follower_commit, AP1]),
    w("positive-crash", "positive", "A follower crashes after persisting its log.", [*replicated0, CR1]),
    w("positive-recover", "positive", "The follower recovers with durable state intact.", [*replicated0, CR1, RC1]),
    w("positive-recover-log-persists", "positive", "Recovery retains the accepted log entry.",
      [*replicated0, CR1, RC1], "small"),
    w("positive-reordered-other-follower", "positive", "A later recipient may process before an earlier one.",
      [*local0, S01, s("SendAppend", "n0", "n2", "1"),
       s("HandleAppend", "n2", "n0", "1", "1"), H10]),
    w("positive-negative-ack", "positive", "A missing previous entry produces a negative acknowledgement.",
      [*local0, s("Propose", "c1"), s("AppendLocal", "n0", "c1"),
       s("SendAppend", "n0", "n2", "2"),
       s("HandleAppend", "n2", "n0", "1", "2")], "medium"),
    w("positive-medium-new-election", "positive", "A second term elects another candidate.",
      conflict_medium[:8], "medium"),
    w("positive-medium-conflicting-leader-entry", "positive",
      "The new leader appends a different entry at the same position.",
      conflict_medium[:10], "medium"),
    w("positive-medium-truncate-conflict", "positive",
      "AppendEntries replaces an uncommitted conflicting suffix.",
      [*conflict_medium, s("HandleAppend", "n0", "n1", "2", "1")], "medium"),
    w("positive-edge-old-entry-survives-election", "positive",
      "A durable old-term entry survives crash and a new election.", edge_old[:-2], "edge"),
    w("positive-edge-current-term-entry", "positive",
      "The new leader appends a current-term entry after the old one.", edge_old, "edge"),
    w("positive-edge-prefix-commit", "positive",
      "Committing the current-term second entry also commits the old prefix.",
      [*edge_old, s("Commit", "n0", "2")], "edge"),
    w("positive-edge-apply-prefix", "positive",
      "The committed two-entry prefix is applied in order.",
      [*edge_old, s("Commit", "n0", "2"), AP0, AP0], "edge"),
    w("positive-higher-term-vote-clears-prior", "positive",
      "A higher-term request supersedes the durable vote from the old term.",
      [E0, V10, s("StartElection", "n2"), s("StartElection", "n2"),
       s("GrantVote", "n1", "n2", "2")], "medium"),
    w("positive-delayed-old-append-rejected", "positive",
      "An old append processed after newer election traffic is rejected.",
      [*local0, s("SendAppend", "n0", "n2", "1"),
       s("StartElection", "n2"), s("StartElection", "n2"),
       s("HandleAppend", "n2", "n0", "1", "1")], "medium"),
    w("positive-identical-append-idempotent", "positive",
      "A later same-term request for the identical entry preserves the log.",
      follower_commit, "small"),
    w("positive-later-leader-completeness", "positive",
      "A later successful leader's election snapshot contains the committed entry.",
      [*committed0, CR1, RC1, s("StartElection", "n1"),
       s("GrantVote", "n2", "n1", "2"), s("BecomeLeader", "n1", "2")], "medium"),
]

negative = [
    w("negative-repeat-propose", "negative", "A client command is submitted once.", [*leader0, P0, P0]),
    w("negative-recover-running", "negative", "A running server cannot recover.", [s("Recover", "n0")]),
    w("negative-repeat-crash", "negative", "A stopped server cannot crash again.", [CR1, CR1]),
    w("negative-start-while-leader", "negative", "A leader does not start another election directly.", [*leader0, E0]),
    w("negative-grant-without-request", "negative", "A vote needs a recorded request.", [V10]),
    w("negative-double-vote", "negative", "A voter cannot support two candidates in one term.",
      [E0, V10, s("StartElection", "n2"), s("GrantVote", "n1", "n2", "1")]),
    w("negative-leader-one-vote", "negative", "One vote is not a three-node quorum.", [E0, L0]),
    w("negative-leader-wrong-term", "negative", "Leadership must use the candidate's current term.",
      [E0, V10, s("BecomeLeader", "n0", "0")]),
    w("negative-append-follower", "negative", "A follower cannot append a client command.", [P0, AL0]),
    w("negative-append-unproposed", "negative", "A leader cannot invent a command.", [*leader0, AL0]),
    w("negative-repeat-local-command", "negative", "The bounded model appends a command once.", [*local0, AL0]),
    w("negative-send-before-entry", "negative", "Replication needs a local entry.", [*leader0, S01]),
    w("negative-send-to-self", "negative", "Append RPCs target another server.",
      [*local0, s("SendAppend", "n0", "n0", "1")]),
    w("negative-handle-absent", "negative", "A follower cannot handle an unsent request.", [H10]),
    w("negative-handle-stopped", "negative", "A crashed follower does not process traffic.",
      [*local0, S01, CR1, H10]),
    w("negative-repeat-handle", "negative", "One concrete request is handled once.", [*replicated0, H10]),
    w("negative-commit-without-replication", "negative", "The leader alone is not a small quorum.",
      [*local0, C01]),
    w("negative-commit-follower", "negative", "Only a leader advances commitment.",
      [*replicated0, s("Commit", "n1", "1")]),
    w("negative-apply-before-commit", "negative", "An uncommitted entry is not applied.",
      [*replicated0, AP0]),
    w("negative-apply-follower-before-commit-index", "negative",
      "A follower needs propagated commit knowledge.", [*committed0, AP1]),
    w("negative-medium-stale-candidate-vote", "negative",
      "A voter with a newer last-log term rejects an empty candidate.",
      [*local0, s("StartElection", "n1"), s("GrantVote", "n0", "n1", "2")], "medium"),
    w("negative-medium-second-leader-same-term", "negative",
      "Intersection prevents another leader in the same term.",
      [E0, V10, L0, s("StartElection", "n2"),
       s("GrantVote", "n1", "n2", "1"), s("BecomeLeader", "n2", "1")], "medium"),
    w("negative-edge-direct-old-term-commit", "negative",
      "A new leader cannot directly commit only its old-term first entry.",
      [*edge_old, s("Commit", "n0", "1")], "edge"),
    w("negative-edge-apply-second-first", "negative",
      "Application cannot skip the first committed command.",
      [*edge_old, s("Commit", "n0", "2"), AP0,
       s("Apply", "n1")], "edge"),
    w("negative-crash-retains-vote", "negative",
      "Crash and recovery do not permit a second vote in the same term.",
      [E0, V10, CR1, RC1, s("StartElection", "n2"),
       s("GrantVote", "n1", "n2", "1")]),
]


SMALL = """CONSTANT
  Server = {n0, n1, n2}
  Command = {c0}
  Quorum = {{n0, n1}, {n0, n2}, {n1, n2}, {n0, n1, n2}}
  MaxTerm = 1
  MaxSlot = 2
  Follower = Follower
  Candidate = Candidate
  Leader = Leader
  None = None
"""
MEDIUM = """CONSTANT
  Server = {n0, n1, n2}
  Command = {c0, c1}
  Quorum = {{n0, n1}, {n0, n2}, {n1, n2}, {n0, n1, n2}}
  MaxTerm = 2
  MaxSlot = 1
  Follower = Follower
  Candidate = Candidate
  Leader = Leader
  None = None
"""
EDGE = """CONSTANT
  Server = {n0}
  Command = {c0, c1}
  Quorum = {{n0}}
  MaxTerm = 2
  MaxSlot = 2
  Follower = Follower
  Candidate = Candidate
  Leader = Leader
  None = None
"""


def cfg(constants: str, spec: str = "Spec",
        invariants: tuple[str, ...] = ("HiddenSafety",),
        properties: tuple[str, ...] = (),
        constraint: str = "StateConstraint") -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}",
             f"CONSTRAINT {constraint}", "CHECK_DEADLOCK FALSE"]
    lines += [f"INVARIANT {x}" for x in invariants]
    lines += [f"PROPERTY {x}" for x in properties]
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_configs() -> None:
    reaches = {
        "proposed": "NoProposed", "crash": "NoCrash",
        "election-req": "NoElectionReq", "votes": "NoVotes",
        "leader": "NoLeader", "log": "NoLog",
        "append-req": "NoAppendReq", "append-resp": "NoAppendResp",
        "commit": "NoCommit", "apply": "NoApply",
    }
    for name, inv in reaches.items():
        write(PRIVATE / f"reach-{name}.cfg", cfg(SMALL, invariants=(inv,)))
    write(PRIVATE / "success-small.cfg", cfg(SMALL))
    write(PRIVATE / "success-medium.cfg",
          cfg(MEDIUM, constraint="HiddenMediumBound"))
    write(PRIVATE / "success-edge.cfg", cfg(EDGE))
    liveness = [
        ("candidate", "Spec", ("HiddenLiveness",)),
        ("required", "Spec", ("HiddenRequiredFairness",)),
        ("fair", "Spec", ("ElectionProgress", "ApplyProgress", "HiddenLiveness")),
        ("no-fair", "NoFairSpec", ("ElectionProgress",)),
        ("no-election", "NoElectionFairSpec", ("ElectionProgress",)),
        ("no-apply", "NoApplyFairSpec", ("ApplyProgress",)),
        ("no-handle", "NoHandleFairSpec", ("DeliveryProgress",)),
        ("no-commit", "NoCommitFairSpec", ("CommitProgress",)),
    ]
    for name, spec, props in liveness:
        constants = SMALL if name == "no-handle" else EDGE
        write(PRIVATE / f"liveness-{name}.cfg",
              cfg(constants, spec=spec, invariants=(), properties=props))


def make_traces() -> None:
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "raft",
        "witnesses": positive + negative,
    }, sort_keys=False, width=120))
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "raft",
        "cases": [
            {"case_id": "no-fair", "omitted": "all protocol fairness", "expected": "election may never start"},
            {"case_id": "no-election", "omitted": "StartElection", "expected": "a stable singleton may remain follower"},
            {"case_id": "no-apply", "omitted": "Apply", "expected": "known commitment may remain unapplied"},
            {"case_id": "no-handle", "omitted": "HandleAppend", "expected": "a live recipient may ignore a request"},
            {"case_id": "no-commit", "omitted": "Commit", "expected": "a quorum-replicated current-term entry may remain uncommitted"},
        ],
    }, sort_keys=False, width=120))


MANIFEST = json.dumps({
    "schema_version": "1.0", "entry_module": "Solution", "mode": "tla",
    "configurations": ["Solution.cfg"], "auxiliary_files": [],
}, indent=2) + "\n"


def make_goldens() -> None:
    GOLDEN.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, GOLDEN / "Solution.tla")
    shutil.copy2(TASK / "public/small.cfg", GOLDEN / "Solution.cfg")
    write(GOLDEN / "submission.json", MANIFEST)
    target = PRIVATE / "oracle"
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, target / "Solution.tla")


def replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise RuntimeError(f"replacement count {source.count(old)} for {old!r}")
    return source.replace(old, new)


def make_mutants() -> None:
    source = ORACLE.read_text(encoding="utf-8")
    transforms = {
        "crash-erases-term": (
            "    /\\ applied' = [applied EXCEPT ![n] = <<>>]\n    /\\ UNCHANGED <<proposed, currentTerm, votedFor, log,\n",
            "    /\\ applied' = [applied EXCEPT ![n] = <<>>]\n    /\\ currentTerm' = [currentTerm EXCEPT ![n] = 0]\n    /\\ UNCHANGED <<proposed, votedFor, log,\n",
        ),
        "crash-erases-log": (
            "    /\\ applied' = [applied EXCEPT ![n] = <<>>]\n    /\\ UNCHANGED <<proposed, currentTerm, votedFor, log,\n",
            "    /\\ applied' = [applied EXCEPT ![n] = <<>>]\n    /\\ log' = [log EXCEPT ![n] = <<>>]\n    /\\ UNCHANGED <<proposed, currentTerm, votedFor,\n",
        ),
        "ignore-candidate-log": ("         /\\ UpToDate(q, v)\n", "         /\\ TRUE \\* MUTANT ignores last-log freshness\n"),
        "double-vote": (
            "         /\\ (t > currentTerm[v] \\/ votedFor[v] \\in {None, c})\n",
            "         /\\ TRUE \\* MUTANT grants a second same-term vote\n",
        ),
        "minority-election": (
            "    /\\ \\E Q \\in Quorum : Q \\subseteq ElectionVotes(c, t)\n",
            "    /\\ c \\in ElectionVotes(c, t) \\* MUTANT self-vote is enough\n",
        ),
        "ignore-prefix-check": ("              /\\ IF PrefixMatches(m, f)\n", "              /\\ IF TRUE\n"),
        "omit-conflict-truncation": (
            "    ELSE Append(SubSeq(log[f], 1, m.index - 1),\n                [term |-> m.entryTerm, cmd |-> m.cmd])\n",
            "    ELSE log[f] \\* MUTANT retains a conflicting suffix\n",
        ),
        "accept-stale-append": ("         /\\ IF t < currentTerm[f]\n", "         /\\ IF FALSE \\* MUTANT processes stale AppendEntries\n"),
        "count-stale-ack": (
            "         a.follower = n /\\ a.leader = l /\\ a.term = t /\\\n",
            "         a.follower = n /\\ a.leader = l /\\\n",
        ),
        "commit-without-quorum": (
            "    /\\ ReplicatedByQuorum(l, currentTerm[l], i)\n",
            "    /\\ TRUE \\* MUTANT commits without a replication quorum\n",
        ),
        "commit-old-term-directly": (
            "    /\\ log[l][i].term = currentTerm[l]\n",
            "    /\\ TRUE \\* MUTANT removes the current-term commit rule\n",
        ),
        "apply-uncommitted": (
            "    /\\ Len(applied[n]) < commitIndex[n]\n    /\\ LET i == Len(applied[n]) + 1\n       IN /\\ [index |-> i, term |-> log[n][i].term,\n               cmd |-> log[n][i].cmd] \\in committed\n",
            "    /\\ Len(applied[n]) < Len(log[n]) \\* MUTANT ignores commit knowledge\n    /\\ LET i == Len(applied[n]) + 1\n       IN /\\ TRUE\n",
        ),
        "omit-apply-fairness": (
            "    /\\ \\A n \\in Server : WF_vars(StartElection(n)) /\\ WF_vars(Apply(n))\n",
            "    /\\ \\A n \\in Server : WF_vars(StartElection(n))\n",
        ),
    }
    kinds = {
        "crash-erases-term": "omitted_recovery_state", "crash-erases-log": "omitted_recovery_state",
        "ignore-candidate-log": "dropped_guard", "double-vote": "dropped_guard",
        "minority-election": "quorum_threshold", "ignore-prefix-check": "dropped_guard",
        "omit-conflict-truncation": "omitted_recovery_state", "accept-stale-append": "stale_epoch",
        "count-stale-ack": "stale_epoch", "commit-without-quorum": "quorum_threshold",
        "commit-old-term-directly": "dropped_guard", "apply-uncommitted": "dropped_guard",
        "omit-apply-fairness": "weakened_fairness",
    }
    witnesses = {
        "crash-erases-term": "positive-recover", "crash-erases-log": "positive-recover-log-persists",
        "ignore-candidate-log": "negative-medium-stale-candidate-vote",
        "double-vote": "negative-double-vote", "minority-election": "negative-leader-one-vote",
        "ignore-prefix-check": "positive-negative-ack",
        "omit-conflict-truncation": "positive-medium-truncate-conflict",
        "accept-stale-append": "old-term reordering safety check",
        "count-stale-ack": "negative-commit-without-replication",
        "commit-without-quorum": "negative-commit-without-replication",
        "commit-old-term-directly": "negative-edge-direct-old-term-commit",
        "apply-uncommitted": "negative-apply-before-commit",
        "omit-apply-fairness": "liveness-no-apply",
    }
    records = []
    for identifier, (old, new) in transforms.items():
        target = MUTANTS / identifier
        target.mkdir(parents=True, exist_ok=True)
        write(target / "Solution.tla", replace_once(source, old, new))
        shutil.copy2(TASK / "public/small.cfg", target / "Solution.cfg")
        write(target / "submission.json", MANIFEST)
        records.append({
            "mutant_id": identifier, "kind": kinds[identifier],
            "description": identifier.replace("-", " "),
            "changed_assumption": identifier.replace("-", " "),
            "distinguishing_witness": witnesses[identifier],
            "machine_distinguished": False, "audit_result_digest": None,
            "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "raft", "mutants": records,
    }, sort_keys=False, width=120))


if __name__ == "__main__":
    make_configs()
    make_traces()
    make_goldens()
    make_mutants()
