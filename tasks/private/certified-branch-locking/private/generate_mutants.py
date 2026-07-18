"""Generate concrete pilot27 mutant submissions from the frozen oracle."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/private/certified-branch-locking"
ORACLE = (TASK / "private/oracle/Solution.tla").read_text()
OUT = ROOT / "curation/mutants/certified-branch-locking"

MUTATIONS = {
    "uncertified-parent": [("    /\\ Certified(parentBlock)\n", "")],
    "non-increasing-proposal-round": [
        ("    /\\ newRound > round[parentBlock]\n", "    /\\ newRound >= round[parentBlock]\n")
    ],
    "repropose-used-block": [("    /\\ ~Proposed(block)\n", "")],
    "honest-same-round-double-vote": [
        ("          /\\ round[block] > maxVoted[replica]\n",
         "          /\\ round[block] >= maxVoted[replica]\n")
    ],
    "proposal-auto-votes": [
        ("    /\\ UNCHANGED <<votes, locked, maxVoted>>\n",
         "    /\\ votes' = [votes EXCEPT ![block] = @ \\cup {CHOOSE replica \\in Correct : TRUE}]\n"
         "    /\\ UNCHANGED <<locked, maxVoted>>\n")
    ],
    "constrain-byzantine-votes": [
        ("    /\\ \\/ replica \\in Faulty\n"
         "       \\/ /\\ replica \\in Correct\n"
         "          /\\ round[block] > maxVoted[replica]\n"
         "          /\\ round[locked[replica]] <= round[parent[block]]\n",
         "    /\\ replica \\in Correct\n"
         "    /\\ round[block] > maxVoted[replica]\n"
         "    /\\ round[locked[replica]] <= round[parent[block]]\n")
    ],
    "vote-unproposed-block": [("    /\\ Proposed(block)\n", "")],
    "vote-forgets-max": [
        ("    /\\ maxVoted' = [maxVoted EXCEPT ![replica] = round[block]]\n",
         "    /\\ maxVoted' = maxVoted\n")
    ],
    "lock-parent-instead-of-grandparent": [
        ("round[parent[parent[block]]]", "round[parent[block]]"),
        ("![replica] = parent[parent[block]]", "![replica] = parent[block]"),
    ],
    "vote-replaces-signatures": [
        ("    /\\ votes' = [votes EXCEPT ![block] = @ \\cup {replica}]\n",
         "    /\\ votes' = [votes EXCEPT ![block] = {replica}]\n")
    ],
    "lock-never-advances": [
        ("    /\\ locked' =\n"
         "         IF round[parent[parent[block]]] > round[locked[replica]]\n"
         "         THEN [locked EXCEPT ![replica] = parent[parent[block]]]\n"
         "         ELSE locked\n",
         "    /\\ locked' = locked\n")
    ],
    "reject-full-quorum": [
        ("Certified(block) == Proposed(block) /\\ votes[block] \\in Quorums",
         "Certified(block) == Proposed(block) /\\ votes[block] \\in Quorums /\\ votes[block] # Replica")
    ],
    "two-signature-certificate": [
        ("Certified(block) == Proposed(block) /\\ votes[block] \\in Quorums",
         "Certified(block) == Proposed(block) /\\ Cardinality(votes[block]) >= 2")
    ],
}

MANIFEST = {
    "schema_version": "1.0",
    "entry_module": "Solution",
    "configurations": ["Solution.cfg"],
    "mode": "tla",
    "auxiliary_files": [],
}

CFG = """CONSTANTS
  Correct = {c0, c1, c2}
  Faulty = {b0}
  Block = {g0, x0, y0, z0}
  Genesis = g0
  Quorums = {{c0, c1, c2}, {c0, c1, b0}, {c0, c2, b0}, {c1, c2, b0}, {c0, c1, c2, b0}}
  MaxRound = 3
  MaxProposed = 4
SPECIFICATION Spec
CONSTRAINT StateConstraint
INVARIANT TypeOK
INVARIANT Safety
CHECK_DEADLOCK FALSE
"""

for mutant_id, replacements in MUTATIONS.items():
    text = ORACLE
    for old, new in replacements:
        count = text.count(old)
        if count != 1:
            raise RuntimeError(f"{mutant_id}: expected one occurrence, got {count}: {old!r}")
        text = text.replace(old, new)
    directory = OUT / mutant_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "Solution.tla").write_text(text)
    (directory / "Solution.cfg").write_text(CFG)
    (directory / "submission.json").write_text(json.dumps(MANIFEST, indent=2) + "\n")
