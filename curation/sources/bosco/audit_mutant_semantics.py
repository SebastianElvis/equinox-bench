#!/usr/bin/env python3
"""Verify that each Bosco mutant is exactly one declared semantic replacement."""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
ORACLE = ROOT / "tasks/dev/bosco/private/oracle/Solution.tla"
MUTANTS = ROOT / "curation/mutants/bosco"

# Each pair is the complete intended source-level semantic delta.  Replacing
# the mutant fragment with the oracle fragment must recover the oracle byte
# for byte; this catches accidental extra edits and ineffective replacements.
DELTAS = {
    "weak-response-threshold": (
        "Cardinality(Responders(p)) >= ResponseThreshold\n"
        "  /\\ HighValues(p) = {}",
        "Cardinality(Responders(p)) >= ResponseThreshold - 1\n"
        "  /\\ HighValues(p) = {}",
    ),
    "count-records-as-responders": (
        "Cardinality(Responders(p)) >= ResponseThreshold\n"
        "  /\\ HighValues(p) = {}",
        "Cardinality(receivedVotes[p]) >= ResponseThreshold\n"
        "  /\\ HighValues(p) = {}",
    ),
    "weak-high-threshold": (
        "value \\in HighValues(p)",
        "Cardinality(VotesFor(p, value)) >= HighThreshold - 1",
    ),
    "strict-high-threshold": (
        "value \\in HighValues(p)",
        "Cardinality(VotesFor(p, value)) >= HighThreshold + 1",
    ),
    "weak-low-threshold": (
        "Cardinality(VotesFor(p, value)) >= LowThreshold",
        "Cardinality(VotesFor(p, value)) >= LowThreshold - 1",
    ),
    "strict-low-threshold": (
        "Cardinality(VotesFor(p, value)) >= LowThreshold",
        "Cardinality(VotesFor(p, value)) >= LowThreshold + 1",
    ),
    "forge-correct-vote": (
        "/\\ sender \\in Faulty \\/ VoteOf(sender, value) \\in sentVotes",
        "/\\ TRUE",
    ),
    "disallow-byzantine-equivocation": (
        "/\\ VoteOf(sender, value) \\notin receivedVotes[receiver]",
        "/\\ ~\\E prior \\in receivedVotes[receiver] : prior.sender = sender",
    ),
    "fallback-ignores-fast-priority": (
        "/\\ HighValues(p) = {}\n  /\\ FallbackValue(p, value)",
        "/\\ FallbackValue(p, value)",
    ),
    "fallback-always-proposal": (
        "/\\ FallbackValue(p, value)",
        "/\\ value = proposal[p]",
    ),
    "fallback-arbitrary-tie": (
        "ELSE value = proposal[p]",
        "ELSE value \\in Value",
    ),
    "send-arbitrary-value": (
        "sentVotes' = sentVotes \\cup {VoteOf(p, proposal[p])}",
        "sentVotes' = sentVotes \\cup\n"
        "    {VoteOf(p, CHOOSE value \\in Value : value # proposal[p])}",
    ),
    "omit-receive-fairness": (
        "/\\ \\A receiver \\in Correct, sender \\in Correct :\n"
        "       WF_vars(ReceiveVote(receiver, sender, proposal[sender]))",
        "/\\ TRUE",
    ),
    "omit-completion-fairness": (
        "/\\ \\A p \\in Correct, value \\in Value :\n"
        "       /\\ WF_vars(EarlyDecide(p, value))\n"
        "       /\\ WF_vars(EnterFallback(p, value))",
        "/\\ TRUE",
    ),
}


def main() -> None:
    oracle = ORACLE.read_text(encoding="utf-8")
    directories = {path.name for path in MUTANTS.iterdir() if path.is_dir()}
    if directories != set(DELTAS):
        raise SystemExit(
            f"mutant inventory mismatch: found={sorted(directories)}, "
            f"declared={sorted(DELTAS)}"
        )

    for identifier, (old, new) in DELTAS.items():
        mutant = (MUTANTS / identifier / "Solution.tla").read_text(
            encoding="utf-8"
        )
        if oracle.count(old) != 1:
            raise SystemExit(f"{identifier}: oracle delta is not unique")
        if mutant.count(new) != 1:
            raise SystemExit(f"{identifier}: mutant delta is not unique")
        if mutant.replace(new, old, 1) != oracle:
            raise SystemExit(f"{identifier}: contains edits beyond declared delta")
        print(f"{identifier}: exact semantic delta")


if __name__ == "__main__":
    main()
