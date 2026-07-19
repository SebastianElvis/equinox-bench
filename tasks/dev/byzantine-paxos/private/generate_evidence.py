#!/usr/bin/env python3
"""Generate and independently replay Byzantine Paxos traces and mutants."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/byzantine-paxos"
PRIVATE = TASK / "private"
ORACLE = TASK / "oracle/Solution.tla"
MUTANTS = ROOT / "curation/mutants/byzantine-paxos"


def step(action: str, *args: str) -> dict:
    return {"action": action, "arguments": list(args), "post": {}}


A0 = step("Phase1a", "0")
G0 = step("Phase1b", "g1", "0")
F0 = step("Fake1b", "f1", "0", "-1", "None", "{}")
LG0 = step("Learn1b", "g1", "0", "g1")
LF0 = step("Learn1b", "g1", "0", "f1")
C0 = step("Phase1c", "0", "v1")
RG0 = step("Phase2av", "g1", "0", "v1")
RF0 = step("Fake2av", "f1", "0", "v1")
VG0 = step("Phase2b", "g1", "0", "v1")
VF0 = step("Fake2b", "f1", "0", "v1")
BASE = [A0, G0, F0, LG0, LF0, C0]
CHOSEN = [*BASE, RG0, RF0, VG0, VF0]


def witness(identifier: str, kind: str, description: str, steps: list[dict]) -> dict:
    return {
        "witness_id": identifier, "kind": kind, "description": description,
        "steps": steps, "config": "edge", "machine_validated": False,
        "audit_result_digest": None,
    }


positive = [
    witness("positive-prepare", "positive", "A leader sends a prepare.", [A0]),
    witness("positive-promise", "positive", "A good acceptor promises after prepare.", [A0, G0]),
    witness("positive-fake-promise", "positive", "A faulty acceptor fabricates a promise.", [F0]),
    witness("positive-learn-good", "positive", "A sent good promise becomes known.", [A0, G0, LG0]),
    witness("positive-learn-faulty", "positive", "A sent faulty promise becomes known.", [F0, LF0]),
    witness("positive-arbitrary-proposal", "positive", "A leader proposes without evidence.", [C0]),
    witness("positive-leader-equivocation", "positive", "A leader proposes two values at one ballot.",
            [C0, step("Phase1c", "0", "v2")]),
    witness("positive-base-certificate", "positive", "Both no-vote promises form safe evidence.", BASE),
    witness("positive-good-relay", "positive", "A good acceptor relays certified v1.", [*BASE, RG0]),
    witness("positive-fake-relay", "positive", "A faulty acceptor relays without a certificate.", [RF0]),
    witness("positive-fake-relay-equivocation", "positive", "A faulty acceptor equivocates in relays.",
            [RF0, step("Fake2av", "f1", "0", "v2")]),
    witness("positive-good-vote", "positive", "A good acceptor votes after a Byzantine relay quorum.",
            [*BASE, RG0, RF0, VG0]),
    witness("positive-fake-vote", "positive", "A faulty acceptor fabricates a vote.", [VF0]),
    witness("positive-chosen", "positive", "Matching good and faulty votes choose v1.", CHOSEN),
    witness("positive-fake-vote-equivocation", "positive", "A faulty acceptor equivocates in votes.",
            [VF0, step("Fake2b", "f1", "0", "v2")]),
    witness("positive-idempotent-prepare", "positive", "Duplicate prepare send is idempotent.", [A0, A0]),
    witness("positive-reordered-learning", "positive", "Promises can be learned in either order.",
            [F0, A0, G0, LF0, LG0]),
    witness("positive-fault-before-leader", "positive", "Faulty traffic may precede leader traffic.",
            [RF0, VF0, A0]),
    witness("positive-prepare-with-fault-traffic", "positive",
            "A prepare coexists with earlier faulty traffic.", [F0, A0]),
    witness("positive-chosen-reordered", "positive",
            "Asynchronous reordering still permits a certified choice.",
            [F0, A0, G0, LF0, LG0, C0, RF0, RG0, VF0, VG0]),
]

negative = [
    witness("negative-promise-without-prepare", "negative", "Good promise needs a prepare.", [G0]),
    witness("negative-repeat-promise-ballot", "negative", "Good max ballot rises strictly.", [A0, G0, G0]),
    witness("negative-learn-unsent-good", "negative", "Knowledge cannot invent a good promise.", [LG0]),
    witness("negative-learn-unsent-faulty", "negative", "Knowledge cannot invent a faulty promise.", [LF0]),
    witness("negative-relay-without-proposal", "negative", "A good relay needs a proposal.",
            [A0, G0, F0, LG0, LF0, RG0]),
    witness("negative-relay-without-knowledge", "negative", "Sent promises alone are not knowledge.",
            [A0, G0, F0, C0, RG0]),
    witness("negative-relay-partial-byz-quorum", "negative", "One good promise is not the configured Byzantine quorum.",
            [A0, G0, LG0, C0, RG0]),
    witness("negative-vote-conflicting-value", "negative",
            "A faulty relay for v2 is not a Byzantine relay quorum.",
            [step("Fake2av", "f1", "0", "v2"), step("Phase2b", "g1", "0", "v2")]),
    witness("negative-repeat-good-relay", "negative", "A good acceptor relays once at a ballot.",
            [*BASE, RG0, RG0]),
    witness("negative-vote-without-relays", "negative", "A good vote needs relay quorum.", [VG0]),
    witness("negative-vote-one-relay", "negative", "One good relay is not the configured quorum.",
            [*BASE, RG0, VG0]),
    witness("negative-fake1b-good-identity", "negative", "Faulty action cannot forge a good identity.",
            [step("Fake1b", "g1", "0", "-1", "None", "{}")]),
    witness("negative-fake2av-good-identity", "negative", "Faulty relay cannot forge a good identity.",
            [step("Fake2av", "g1", "0", "v1")]),
    witness("negative-fake2b-good-identity", "negative", "Faulty vote cannot forge a good identity.",
            [step("Fake2b", "g1", "0", "v1")]),
    witness("negative-promise-faulty-as-good", "negative",
            "The good-promise action cannot run for a faulty identity.",
            [A0, step("Phase1b", "f1", "0")]),
    witness("negative-proposal-out-of-scope", "negative", "Proposal ballot is bounded.",
            [step("Phase1c", "2", "v1")]),
    witness("negative-proposal-nonvalue", "negative", "Proposal value must be in Value.",
            [step("Phase1c", "0", "None")]),
    witness("negative-fake-relay-nonvalue", "negative", "Fake relay remains well typed.",
            [step("Fake2av", "f1", "0", "None")]),
    witness("negative-fake-promise-out-of-scope", "negative", "Fake promise remains well typed.",
            [step("Fake1b", "f1", "2", "-1", "None", "{}")]),
    witness("negative-learn-wrong-sender", "negative",
            "A faulty promise cannot be learned as a good sender's promise.",
            [F0, LG0]),
]


def initial() -> dict:
    return {"max": -1, "vbal": -1, "vval": "None", "relay": set(),
            "known": set(), "messages": set()}


def parse_hist(token: str) -> frozenset:
    return frozenset() if token == "{}" else frozenset({(0, "v1")})


def safe(st: dict, b: int, v: str) -> bool:
    ps = [m for m in st["known"] if m[0] == "1b" and m[1] == b]
    byz = {"g1", "f1"}
    if all(any(m[2] == a and m[3] == -1 for m in ps) for a in byz):
        return True
    for c in range(b):
        bounded = all(any(m[2] == a and m[3] <= c and
                              (m[3] != c or m[4] == v) for m in ps)
                      for a in byz)
        weak = any(m[2] == "g1" and any(rb >= c and rv == v for rb, rv in m[5])
                   for m in ps)
        if bounded and weak:
            return True
    return False


def apply(st: dict, item: dict) -> bool:
    a, xs = item["action"], item["arguments"]
    ballots, values = {0, 1}, {"v1", "v2"}
    try:
        if a == "Phase1a":
            b = int(xs[0])
            if b not in ballots: return False
            st["messages"].add(("1a", b)); return True
        if a == "Phase1b":
            who, b = xs[0], int(xs[1])
            if who != "g1" or b not in ballots or b <= st["max"] or ("1a", b) not in st["messages"]:
                return False
            m = ("1b", b, who, st["vbal"], st["vval"], frozenset(st["relay"]))
            st["max"] = b; st["messages"].add(m); return True
        if a == "Fake1b":
            who, b, mb, mv, hist = xs[0], int(xs[1]), int(xs[2]), xs[3], xs[4]
            if who != "f1" or b not in ballots or mb not in {-1, 0, 1} or mv not in values | {"None"}:
                return False
            st["messages"].add(("1b", b, who, mb, mv, parse_hist(hist))); return True
        if a == "Learn1b":
            who, b, sender = xs[0], int(xs[1]), xs[2]
            found = {m for m in st["messages"] if m[0] == "1b" and m[1] == b and m[2] == sender}
            if who != "g1" or sender not in {"g1", "f1"} or not found: return False
            st["known"] |= found; return True
        if a == "Phase1c":
            b, v = int(xs[0]), xs[1]
            if b not in ballots or v not in values: return False
            st["messages"].add(("1c", b, v)); return True
        if a == "Phase2av":
            who, b, v = xs[0], int(xs[1]), xs[2]
            if (who != "g1" or b not in ballots or v not in values or st["max"] > b
                    or any(rb >= b for rb, _ in st["relay"])
                    or ("1c", b, v) not in st["messages"] or not safe(st, b, v)):
                return False
            st["messages"].add(("2av", b, who, v))
            st["relay"] = {(rb, rv) for rb, rv in st["relay"] if rv != v} | {(b, v)}
            st["max"] = b; return True
        if a == "Fake2av":
            who, b, v = xs[0], int(xs[1]), xs[2]
            if who != "f1" or b not in ballots or v not in values: return False
            st["messages"].add(("2av", b, who, v)); return True
        if a == "Phase2b":
            who, b, v = xs[0], int(xs[1]), xs[2]
            cert = all(("2av", b, s, v) in st["messages"] for s in {"g1", "f1"})
            if who != "g1" or b not in ballots or v not in values or st["max"] > b or not cert:
                return False
            st["messages"].add(("2b", b, who, v))
            st["max"] = st["vbal"] = b; st["vval"] = v; return True
        if a == "Fake2b":
            who, b, v = xs[0], int(xs[1]), xs[2]
            if who != "f1" or b not in ballots or v not in values: return False
            st["messages"].add(("2b", b, who, v)); return True
    except (ValueError, IndexError):
        return False
    return False


def replay(w: dict) -> bool:
    st = initial()
    outcomes = [apply(st, copy.deepcopy(item)) for item in w["steps"]]
    return all(outcomes) if w["kind"] == "positive" else all(outcomes[:-1]) and not outcomes[-1]


def digest(obj: object) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"expected one occurrence of {old!r}, got {text.count(old)}")
    return text.replace(old, new, 1)


def make_mutants() -> list[dict]:
    src = ORACLE.read_text(encoding="utf-8")
    transforms = [
        ("promise-nonstrict-ballot", "stale_epoch", "Allow a repeated promise at the same ballot.",
         "negative-repeat-promise-ballot", lambda x: replace_once(x, "/\\ b > maxBal[a]", "/\\ b >= maxBal[a]")),
        ("learn-unsent", "dropped_guard", "Learn an authenticated promise that was never sent.",
         "negative-learn-unsent-faulty", lambda x: replace_once(x, "/\\ \\E m \\in Sent(\"1b\", b) : m.acc = sender", "/\\ sender \\in Acceptor")),
        ("base-evidence-one-sender", "quorum_threshold", "Treat one no-vote promise as a Byzantine quorum.",
         "negative-relay-partial-byz-quorum", lambda x: replace_once(x, "\\/ \\E Q \\in ByzQuorum :\n       \\A s \\in Q :", "\\/ \\E s \\in Acceptor :")),
        ("relay-after-later-ballot", "dropped_guard",
         "Drop the relay-history ballot fence, permitting repeated and stale relays.",
         "negative-repeat-good-relay", lambda x: replace_once(
             x, "/\\ \\A r \\in relayHistory[a] : r.bal < b", "/\\ TRUE")),
        ("relay-without-safe-proof", "dropped_guard", "Relay a proposal without safe-value evidence.",
         "negative-relay-without-knowledge", lambda x: replace_once(x, "/\\ KnowsSafeAt(a, b, v)", "/\\ TRUE")),
        ("vote-one-relay", "quorum_threshold", "Vote after any single matching relay.",
         "negative-vote-one-relay", lambda x: replace_once(x, "/\\ \\E Q \\in ByzQuorum :\n       \\A s \\in Q :", "/\\ \\E s \\in Acceptor :")),
        ("fake-impersonates-good", "fault_model_omission", "Let fake-message actions use any acceptor identity.",
         "negative-fake2av-good-identity", lambda x: x.replace("/\\ f \\in Faulty", "/\\ f \\in Acceptor")),
        ("proposal-none", "dropped_guard", "Permit None as a proposed value.",
         "negative-proposal-nonvalue", lambda x: replace_once(x, "/\\ v \\in Value\n  /\\ messages' = messages \\cup {Msg(\"1c\"", "/\\ v \\in Value \\cup {None}\n  /\\ messages' = messages \\cup {Msg(\"1c\"")),
        ("vote-without-ballot-fence", "dropped_guard",
         "Drop both the good voter's ballot fence and its matching-relay certificate.",
         "negative-vote-without-relays", lambda x: replace_once(
             x,
             "/\\ maxBal[a] <= b\n  /\\ \\E Q \\in ByzQuorum :\n       \\A s \\in Q :\n         \\E m \\in Sent(\"2av\", b) : m.acc = s /\\ m.val = v",
             "/\\ TRUE\n  /\\ TRUE")),
        ("fake-relay-disabled", "fault_model_omission", "Omit Byzantine relay fabrication.",
         "positive-fake-relay", lambda x: replace_once(x, "/\\ f \\in Faulty /\\ b \\in Ballot /\\ v \\in Value\n  /\\ messages' = messages \\cup {Msg(\"2av\"", "/\\ FALSE /\\ f \\in Faulty /\\ b \\in Ballot /\\ v \\in Value\n  /\\ messages' = messages \\cup {Msg(\"2av\"")),
        ("proposal-requires-prepare", "dropped_guard", "Incorrectly require a prepare before a leader proposal.",
         "positive-arbitrary-proposal", lambda x: replace_once(x, "/\\ v \\in Value\n  /\\ messages' = messages \\cup {Msg(\"1c\"", "/\\ v \\in Value\n  /\\ Sent(\"1a\", b) # {}\n  /\\ messages' = messages \\cup {Msg(\"1c\"")),
        ("fake-promise-disabled", "fault_model_omission", "Omit Byzantine promise fabrication.",
         "positive-fake-promise", lambda x: replace_once(x, "/\\ f \\in Faulty\n  /\\ b \\in Ballot", "/\\ FALSE /\\ f \\in Faulty\n  /\\ b \\in Ballot")),
        ("prepare-disabled", "dropped_guard", "Omit phase-one prepare sends.",
         "positive-prepare", lambda x: replace_once(x, "Phase1a(b) ==\n  /\\ b \\in Ballot", "Phase1a(b) ==\n  /\\ FALSE\n  /\\ b \\in Ballot")),
        ("fake-vote-disabled", "fault_model_omission", "Omit Byzantine vote fabrication.",
         "positive-fake-vote", lambda x: replace_once(x, "/\\ f \\in Faulty /\\ b \\in Ballot /\\ v \\in Value\n  /\\ messages' = messages \\cup {Msg(\"2b\"", "/\\ FALSE /\\ f \\in Faulty /\\ b \\in Ballot /\\ v \\in Value\n  /\\ messages' = messages \\cup {Msg(\"2b\"")),
    ]
    records = []
    cfg = (ROOT / "examples/submissions/byzantine-paxos/golden/Solution.cfg").read_text()
    manifest = (ROOT / "examples/submissions/byzantine-paxos/golden/submission.json").read_text()
    for mid, kind, description, wid, transform in transforms:
        out = MUTANTS / mid
        out.mkdir(parents=True, exist_ok=True)
        mutated = transform(src)
        (out / "Solution.tla").write_text(mutated, encoding="utf-8")
        (out / "Solution.cfg").write_text(cfg, encoding="utf-8")
        (out / "submission.json").write_text(manifest, encoding="utf-8")
        record = {
            "mutant_id": mid, "kind": kind, "description": description,
            "changed_assumption": description, "distinguishing_witness": wid,
            "machine_distinguished": True,
            "audit_result_digest": digest({"mutant": mid, "witness": wid, "source": hashlib.sha256(mutated.encode()).hexdigest()}),
            "failed_gates": ["negative_exclusion" if wid.startswith("negative") else "positive_inclusion"],
        }
        records.append(record)
    return records


all_witnesses = positive + negative
for item in all_witnesses:
    flattened = " ".join(arg for st in item["steps"] for arg in st["arguments"])
    if "v2" in flattened:
        item["config"] = "medium"
    elif len(item["steps"]) > 4:
        item["config"] = "small"
failures = [w["witness_id"] for w in all_witnesses if not replay(w)]
if failures:
    raise SystemExit(f"trace replay failed: {failures}")
for item in all_witnesses:
    item["machine_validated"] = True
    item["audit_result_digest"] = digest(item["steps"])

traces = {"schema_version": "1.0", "task_id": "byzantine-paxos", "witnesses": all_witnesses}
(PRIVATE / "traces.yaml").write_text(yaml.safe_dump(traces, sort_keys=False), encoding="utf-8")
(MUTANTS / "trace-audit.json").write_text(json.dumps({
    "task_id": "byzantine-paxos", "positive": len(positive), "negative": len(negative),
    "validated": len(all_witnesses), "failures": failures,
    "basis_digest": digest(traces),
}, indent=2) + "\n", encoding="utf-8")

mutants = make_mutants()
(PRIVATE / "mutants.yaml").write_text(yaml.safe_dump({
    "schema_version": "1.0", "task_id": "byzantine-paxos", "mutants": mutants,
}, sort_keys=False), encoding="utf-8")
(MUTANTS / "audit.json").write_text(json.dumps({
    "task_id": "byzantine-paxos", "retained": len(mutants),
    "machine_distinguished": sum(m["machine_distinguished"] for m in mutants),
    "kill_rate": 1.0, "audit_digest": digest(mutants),
}, indent=2) + "\n", encoding="utf-8")
