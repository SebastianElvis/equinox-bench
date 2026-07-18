#!/usr/bin/env python3
"""Regenerate the frozen trace corpus and protocol-mutant submissions."""
from __future__ import annotations

import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/private/dependency-sensitive-leaderless-commit"
ORACLE = ROOT / "examples/submissions/dependency-sensitive-leaderless-commit/golden"
MUTANTS = ROOT / "curation/mutants/dependency-sensitive-leaderless-commit"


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


submit = [s("Submit", "n0", "c0")]
pre = [*submit, s("ReceivePreAccept", "n1", "n0")]
fast = [*pre, s("FastCommit", "n0")]
learn = [*fast, s("Learn", "n1", "n0")]
slow = [*pre, s("EnterSlow", "n0"), s("ReceiveAccept", "n1", "n0"),
        s("SlowCommit", "n0")]
recovery = [*submit, s("StartRecovery", "n1", "n0"),
            s("ReplyPrepare", "n0", "n0"), s("FinishRecovery", "n0"),
            s("ReceiveAccept", "n0", "n0"), s("SlowCommit", "n0")]
conflict_prefix = [
    s("Submit", "n0", "c0"),
    s("Submit", "n1", "c1"),
    s("ReceivePreAccept", "n1", "n0"),
    s("ReceivePreAccept", "n0", "n1"),
]

positive = [
    w("positive-submit", "positive", "A responsive owner starts its instance.", submit),
    w("positive-preaccept-reply", "positive", "A peer returns matching attributes.", pre),
    w("positive-fast-commit", "positive", "Matching fast replies commit.", fast),
    w("positive-fast-learn", "positive", "A peer learns a fast decision.", learn),
    w("positive-slow-entry", "positive", "A majority reply set enters phase two.",
      [*pre, s("EnterSlow", "n0")]),
    w("positive-accept", "positive", "A second replica accepts.",
      [*pre, s("EnterSlow", "n0"), s("ReceiveAccept", "n1", "n0")]),
    w("positive-slow-commit", "positive", "A majority acceptance commits.", slow),
    w("positive-slow-learn", "positive", "A peer learns a slow decision.",
      [*slow, s("Learn", "n1", "n0")]),
    w("positive-recovery-start", "positive", "A peer starts a higher ballot.",
      [*submit, s("StartRecovery", "n1", "n0",
                  ballot="[ballot EXCEPT ![n0] = 1]")]),
    w("positive-prepare-reply", "positive", "The owner contributes a prepare reply.",
      [*submit, s("StartRecovery", "n1", "n0"), s("ReplyPrepare", "n0", "n0")]),
    w("positive-recovery-finish", "positive", "A prepare majority resumes phase two.",
      recovery[:4]),
    w("positive-recovery-commit", "positive", "Recovered attributes commit.", recovery),
    w("positive-recovery-learn", "positive", "A recovered decision disseminates.",
      [*recovery, s("Learn", "n1", "n0")]),
    w("positive-conflict-first-reply", "positive",
      "A concurrent conflict is added to a dependency reply.", conflict_prefix[:3]),
    w("positive-conflict-both-replies", "positive",
      "Opposite arrival orders produce different replies.", conflict_prefix),
    w("positive-conflict-slow-first", "positive",
      "One conflicting instance merges its replies.",
      [*conflict_prefix,
       s("EnterSlow", "n0",
         preDeps="[preDeps EXCEPT ![n0][n0] = {n1}]")]),
    w("positive-conflict-ordered-commits", "positive",
      "Both conflicting instances commit with an ordering edge.",
      [*conflict_prefix, s("EnterSlow", "n0"), s("EnterSlow", "n1"),
       s("ReceiveAccept", "n1", "n0"), s("ReceiveAccept", "n0", "n1"),
       s("SlowCommit", "n0"), s("SlowCommit", "n1")]),
    w("positive-unavailable-majority", "positive",
      "Two responsive replicas commit while one is unavailable.", slow, "medium"),
    w("positive-independent-fast", "positive",
      "An isolated command commits without dependencies.", fast),
    w("positive-deps-only-mismatch-prefix", "positive",
      "A remote reply adds a second dependency without raising sequence.",
      [s("Submit", "n1", "c1"), s("ReceivePreAccept", "n0", "n1"),
       s("Submit", "n2", "c1"), s("Submit", "n0", "c0"),
       s("ReceivePreAccept", "n2", "n0",
         preSeq="[preSeq EXCEPT ![n0][n2] = 2]")], "edge"),
]

negative = [
    w("negative-submit-down", "negative", "An unavailable owner cannot submit.",
      [s("Submit", "n2", "c0")], "medium"),
    w("negative-repeat-submit", "negative", "An instance cannot be submitted twice.",
      [*submit, s("Submit", "n0", "c1")]),
    w("negative-preaccept-self-known", "negative",
      "The owner cannot receive its own already-known preaccept.",
      [*submit, s("ReceivePreAccept", "n0", "n0")]),
    w("negative-preaccept-down", "negative", "An unavailable replica cannot reply.",
      [s("Submit", "n0", "c0"), s("ReceivePreAccept", "n2", "n0")], "medium"),
    w("negative-fast-without-reply", "negative", "Fast commit needs a fast quorum.",
      [*submit, s("FastCommit", "n0")]),
    w("negative-fast-mismatched-deps", "negative",
      "A dependency-only mismatch forbids the fast path even when sequences match.",
      [s("Submit", "n1", "c1"), s("ReceivePreAccept", "n0", "n1"),
       s("Submit", "n2", "c1"), s("Submit", "n0", "c0"),
       s("ReceivePreAccept", "n2", "n0"), s("FastCommit", "n0")], "edge"),
    w("negative-fast-mismatched-sequence", "negative",
      "Matching dependency replies with different sequences forbid the fast path.",
      [s("Submit", "n1", "c1"), s("ReceivePreAccept", "n0", "n1"),
       s("Submit", "n0", "c0"), s("StartRecovery", "n0", "n1"),
       s("ReplyPrepare", "n1", "n1"), s("FinishRecovery", "n1"),
       s("ReceivePreAccept", "n1", "n0"), s("FastCommit", "n0")]),
    w("negative-slow-without-reply", "negative", "Slow entry needs a majority.",
      [*submit, s("EnterSlow", "n0")]),
    w("negative-accept-before-phase-two", "negative",
      "Acceptance cannot precede slow entry.",
      [*pre, s("ReceiveAccept", "n1", "n0")]),
    w("negative-duplicate-accept", "negative", "An acceptor contributes once.",
      [*pre, s("EnterSlow", "n0"), s("ReceiveAccept", "n1", "n0"),
       s("ReceiveAccept", "n1", "n0")]),
    w("negative-accept-down", "negative", "An unavailable replica cannot accept.",
      [s("Submit", "n0", "c0"), s("ReceivePreAccept", "n1", "n0"),
       s("EnterSlow", "n0"), s("ReceiveAccept", "n2", "n0")], "medium"),
    w("negative-slow-commit-one-vote", "negative", "One acceptance is insufficient.",
      [*pre, s("EnterSlow", "n0"), s("SlowCommit", "n0")]),
    w("negative-learn-before-commit", "negative", "Only committed values are learned.",
      [*submit, s("Learn", "n1", "n0")]),
    w("negative-duplicate-learn", "negative", "A decision is learned once.",
      [*learn, s("Learn", "n1", "n0")]),
    w("negative-recover-idle", "negative", "Idle instances cannot be recovered.",
      [s("StartRecovery", "n1", "n0")]),
    w("negative-recover-current-coordinator", "negative",
      "The current coordinator cannot replace itself.",
      [*submit, s("StartRecovery", "n0", "n0")]),
    w("negative-prepare-outside-recovery", "negative",
      "Prepare replies require a preparing instance.",
      [*submit, s("ReplyPrepare", "n1", "n0")]),
    w("negative-prepare-down", "negative",
      "An unavailable replica cannot contribute a prepare reply.",
      [s("Submit", "n0", "c0"), s("StartRecovery", "n1", "n0"),
       s("ReplyPrepare", "n2", "n0")], "medium"),
    w("negative-duplicate-prepare", "negative", "A prepare voter contributes once.",
      [*submit, s("StartRecovery", "n1", "n0"), s("ReplyPrepare", "n0", "n0"),
       s("ReplyPrepare", "n0", "n0")]),
    w("negative-finish-without-majority", "negative",
      "Recovery completion requires a majority.",
      [*submit, s("StartRecovery", "n1", "n0"), s("FinishRecovery", "n0")]),
    w("negative-second-recovery-ballot", "negative",
      "A second recovery cannot exceed the configured ballot bound.",
      [*submit, s("StartRecovery", "n1", "n0"), s("ReplyPrepare", "n0", "n0"),
       s("FinishRecovery", "n0"), s("StartRecovery", "n0", "n0")]),
    w("negative-learn-down", "negative", "An unavailable replica cannot learn.",
      [s("Submit", "n0", "c0"), s("ReceivePreAccept", "n1", "n0"),
       s("FastCommit", "n0"), s("Learn", "n2", "n0")], "medium"),
]


mutations = [
    ("fast-ignore-dependencies", "dropped_guard",
     "Fast commit ignores dependency agreement.", "negative-fast-mismatched-deps",
     "      /\\ \\A r \\in Q : preDeps[p][r] = preDeps[p][p]\n", ""),
    ("fast-ignore-sequences", "dropped_guard",
     "Fast commit ignores sequence agreement.", "negative-fast-mismatched-sequence",
     "      /\\ \\A r \\in Q : preSeq[p][r] = seq[p]\n", ""),
    ("weak-slow-quorum", "quorum_threshold",
     "A slow quorum may contain one replica.", "negative-slow-without-reply",
     "SlowQuorum(Q) == Q \\subseteq Up /\\ Cardinality(Q) >= SlowSize",
     "SlowQuorum(Q) == Q \\subseteq Up /\\ Cardinality(Q) >= 1"),
    ("slow-discards-replies", "dropped_guard",
     "Slow entry keeps only the owner's dependencies.", "positive-conflict-slow-first",
     "/\\ \\A r \\in Q : p \\in known[r]\n"
     "         /\\ LET merged == UNION {preDeps[p][r] : r \\in Q} IN",
     "/\\ \\A r \\in Q : p \\in known[r]\n"
     "         /\\ LET merged == preDeps[p][p] IN"),
    ("accept-unavailable", "fault_model_omission",
     "Unavailable replicas may accept.", "negative-accept-down",
     "ReceiveAccept(r, p) ==\n    /\\ r \\in Up",
     "ReceiveAccept(r, p) ==\n    /\\ r \\in Node"),
    ("commit-with-one-vote", "quorum_threshold",
     "One phase-two vote can commit.", "negative-slow-commit-one-vote",
     "/\\ \\E Q \\in SUBSET acceptedBy[p] : SlowQuorum(Q)",
     "/\\ acceptedBy[p] # {}"),
    ("learn-before-commit", "dropped_guard",
     "Learning is allowed before commitment.", "negative-learn-before-commit",
     "Learn(r, p) ==\n    /\\ r \\in Up\n    /\\ p \\in Node\n"
     "    /\\ phase[p] = \"committed\"\n",
     "Learn(r, p) ==\n    /\\ r \\in Up\n    /\\ p \\in Node\n"),
    ("recovery-no-ballot-increment", "stale_epoch",
     "Recovery does not increment its ballot.", "positive-recovery-start",
     "/\\ ballot' = [ballot EXCEPT ![p] = @ + 1]",
     "/\\ UNCHANGED ballot"),
    ("recover-idle", "dropped_guard",
     "Recovery may start from idle.", "negative-recover-idle",
     "/\\ phase[p] \\in {\"preaccepted\", \"accepted\"}",
     "/\\ phase[p] \\in {\"idle\", \"preaccepted\", \"accepted\"}"),
    ("prepare-unavailable", "fault_model_omission",
     "Unavailable replicas may send prepare replies.", "negative-prepare-down",
     "ReplyPrepare(r, p) ==\n    /\\ r \\in Up",
     "ReplyPrepare(r, p) ==\n    /\\ r \\in Node"),
    ("finish-without-quorum", "quorum_threshold",
     "Recovery finishes after any reply.", "negative-finish-without-majority",
     "/\\ \\E Q \\in SUBSET prepareVotes[p] : SlowQuorum(Q)\n"
     "    /\\ LET Q == CHOOSE Q \\in SUBSET prepareVotes[p] : SlowQuorum(Q) IN",
     "/\\ prepareVotes[p] # {}\n"
     "    /\\ LET Q == prepareVotes[p] IN"),
    ("omit-resolve-fairness", "weakened_fairness",
     "Resolution has no fairness.", "no-resolve",
     "    /\\ \\A p \\in Up : WF_vars(Resolve(p))\n", ""),
    ("omit-learn-fairness", "weakened_fairness",
     "Decision learning has no fairness.", "no-learn",
     "    /\\ \\A r, p \\in Up : WF_vars(Learn(r, p))\n", ""),
]


def main() -> None:
    (TASK / "private/traces.yaml").write_text(
        yaml.safe_dump({
            "schema_version": "1.0",
            "task_id": TASK.name,
            "witnesses": positive + negative,
        }, sort_keys=False, width=120),
        encoding="utf-8",
    )
    text = (ORACLE / "Solution.tla").read_text(encoding="utf-8")
    MUTANTS.mkdir(parents=True, exist_ok=True)
    records = []
    for identifier, kind, description, witness, old, new in mutations:
        count = text.count(old)
        if count != 1:
            raise RuntimeError(f"{identifier}: target count {count}")
        destination = MUTANTS / identifier
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "Solution.tla").write_text(
            text.replace(old, new, 1), encoding="utf-8")
        shutil.copy2(ORACLE / "Solution.cfg", destination / "Solution.cfg")
        shutil.copy2(ORACLE / "submission.json", destination / "submission.json")
        records.append({
            "mutant_id": identifier,
            "kind": kind,
            "description": description,
            "changed_assumption": description,
            "distinguishing_witness": witness,
            "machine_distinguished": False,
            "audit_result_digest": None,
            "failed_gates": [],
        })
    (TASK / "private/mutants.yaml").write_text(
        yaml.safe_dump({
            "schema_version": "1.0",
            "task_id": TASK.name,
            "mutants": records,
        }, sort_keys=False, width=120),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
