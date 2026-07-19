#!/usr/bin/env python3
"""Generate Bosco development-task evidence, configs, and mutants."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
TASK = ROOT / "tasks/dev/bosco"
PRIVATE = TASK / "private"
ORACLE = PRIVATE / "oracle/Solution.tla"
MUTANTS = ROOT / "curation/mutants/bosco"


def step(action: str, *arguments: str, **post: str) -> dict:
    return {"action": action, "arguments": list(arguments), "post": post}


def witness(identifier: str, kind: str, description: str,
            steps: list[dict], config: str = "small") -> dict:
    return {
        "witness_id": identifier, "kind": kind, "description": description,
        "steps": steps, "config": config, "machine_validated": False,
        "audit_result_digest": None,
    }


S0, S1, S2 = (step("SendVote", p) for p in ("n0", "n1", "n2"))
R000 = step("ReceiveVote", "n0", "n0", "v0")
R010 = step("ReceiveVote", "n0", "n1", "v0")
R020 = step("ReceiveVote", "n0", "n2", "v0")
R031 = step("ReceiveVote", "n0", "n3", "v1")
R030 = step("ReceiveVote", "n0", "n3", "v0")

unanimous_sent = [S0, S1, S2]
three_zero = [*unanimous_sent, R000, R010, R020]
early_zero = [*three_zero, R030, step("EarlyDecide", "n0", "v0")]
unique_zero_fallback = [
    S0, S1, S2,
    step("ReceiveVote", "n0", "n0", "v1"),
    step("ReceiveVote", "n0", "n1", "v0"),
    step("ReceiveVote", "n0", "n2", "v0"),
    step("EnterFallback", "n0", "v0"),
]
tie_zero_fallback = [
    S0, S1, S2, R000,
    step("ReceiveVote", "n0", "n1", "v1"),
    R030, R031,
    step("EnterFallback", "n0", "v0"),
]

positive = [
    witness("positive-send-first-vote", "positive",
            "A correct process broadcasts its proposal.", [S0]),
    witness("positive-send-all-correct", "positive",
            "Every correct process may broadcast.", unanimous_sent),
    witness("positive-self-receive", "positive",
            "A process may count its own sent vote.", [S0, R000]),
    witness("positive-correct-receive", "positive",
            "A sent correct vote reaches another process.",
            [S0, S1, step("ReceiveVote", "n1", "n0", "v0")]),
    witness("positive-faulty-zero", "positive",
            "A Byzantine identity may selectively expose value zero.",
            [S0, R030]),
    witness("positive-faulty-one", "positive",
            "A Byzantine identity may selectively expose value one.",
            [S0, R031]),
    witness("positive-faulty-equivocation", "positive",
            "One Byzantine identity may expose both values to one receiver.",
            [S0, R030, R031]),
    witness("positive-response-three", "positive",
            "Three distinct identities meet the four-node response threshold.",
            three_zero),
    witness("positive-unique-zero-fallback", "positive",
            "A unique low-threshold zero becomes the fallback estimate.",
            unique_zero_fallback),
    witness("positive-unique-one-fallback", "positive",
            "A unique low-threshold one becomes the fallback estimate.",
            [S0, S1, S2,
             step("ReceiveVote", "n0", "n0", "v1"),
             step("ReceiveVote", "n0", "n1", "v1"),
             step("ReceiveVote", "n0", "n2", "v0"),
             step("EnterFallback", "n0", "v1")]),
    witness("positive-tie-retains-zero", "positive",
            "When both values meet the low threshold, proposal zero is retained.",
            tie_zero_fallback),
    witness("positive-tie-retains-one", "positive",
            "When both values meet the low threshold, proposal one is retained.",
            [S0, S1, S2,
             step("ReceiveVote", "n0", "n0", "v1"),
             step("ReceiveVote", "n0", "n1", "v0"),
             R030, R031, step("EnterFallback", "n0", "v1")]),
    witness("positive-high-threshold-zero", "positive",
            "Four zero records meet the strict high threshold.", early_zero),
    witness("positive-high-threshold-one", "positive",
            "Four one records meet the strict high threshold.",
            [S0, S1, S2,
             step("ReceiveVote", "n0", "n0", "v1"),
             step("ReceiveVote", "n0", "n1", "v1"),
             step("ReceiveVote", "n0", "n2", "v1"),
             R031, step("EarlyDecide", "n0", "v1")]),
    witness("positive-early-and-compatible-fallback", "positive",
            "An early zero forces another process's fallback estimate to zero.",
            [*early_zero,
             step("ReceiveVote", "n1", "n0", "v0"),
             step("ReceiveVote", "n1", "n1", "v0"),
             step("ReceiveVote", "n1", "n3", "v1"),
             step("EnterFallback", "n1", "v0")]),
    witness("positive-independent-receivers", "positive",
            "Two receivers may observe different Byzantine votes.",
            [S0, S1, R030,
             step("ReceiveVote", "n1", "n3", "v1")]),
    witness("positive-medium-parity-retains-zero", "positive",
            "With four responses split two-two, neither value exceeds the low threshold and zero is retained.",
            [step("SendVote", "n0"), step("SendVote", "n1"),
             step("SendVote", "n2"), step("SendVote", "n3"),
             step("ReceiveVote", "n0", "n0", "v0"),
             step("ReceiveVote", "n0", "n1", "v0"),
             step("ReceiveVote", "n0", "n2", "v1"),
             step("ReceiveVote", "n0", "n3", "v1"),
             step("EnterFallback", "n0", "v0")], "medium"),
    witness("positive-medium-parity-retains-one", "positive",
            "The even-parity fallback also retains proposal one.",
            [step("SendVote", "n0"), step("SendVote", "n1"),
             step("SendVote", "n2"), step("SendVote", "n3"),
             step("ReceiveVote", "n0", "n0", "v1"),
             step("ReceiveVote", "n0", "n1", "v1"),
             step("ReceiveVote", "n0", "n2", "v0"),
             step("ReceiveVote", "n0", "n3", "v0"),
             step("EnterFallback", "n0", "v1")], "medium"),
    witness("positive-edge-send", "positive",
            "The singleton broadcasts its proposal.",
            [step("SendVote", "n0")], "edge"),
    witness("positive-edge-early-zero", "positive",
            "The singleton decides zero in one vote latency.",
            [step("SendVote", "n0"),
             step("ReceiveVote", "n0", "n0", "v0"),
             step("EarlyDecide", "n0", "v0")], "edge"),
    witness("positive-edge-early-one", "positive",
            "The singleton decides one in one vote latency.",
            [step("SendVote", "n0"),
             step("ReceiveVote", "n0", "n0", "v1"),
             step("EarlyDecide", "n0", "v1")], "edge"),
]

negative = [
    witness("negative-repeat-send", "negative",
            "A correct process broadcasts once.", [S0, S0]),
    witness("negative-faulty-send-action", "negative",
            "Faulty traffic is not inserted through SendVote.",
            [step("SendVote", "n3")]),
    witness("negative-receive-before-local-send", "negative",
            "A process receives only after entering collection.",
            [step("ReceiveVote", "n0", "n3", "v0")]),
    witness("negative-unsent-correct-vote", "negative",
            "A receiver cannot invent an unsent correct vote.",
            [S0, step("ReceiveVote", "n0", "n1", "v0")]),
    witness("negative-forged-correct-value", "negative",
            "A correct identity cannot be attributed the opposite proposal.",
            [S0, step("ReceiveVote", "n0", "n0", "v0"),
             step("ReceiveVote", "n0", "n0", "v1")]),
    witness("negative-duplicate-vote-record", "negative",
            "An exact vote record is counted once.", [S0, R000, R000]),
    witness("negative-faulty-receiver", "negative",
            "Only correct receiver state is modeled.",
            [step("ReceiveVote", "n3", "n3", "v0")]),
    witness("negative-unknown-sender", "negative",
            "An undeclared identity cannot vote.",
            [S0, step("ReceiveVote", "n0", "n4", "v0")]),
    witness("negative-unknown-value", "negative",
            "Votes carry only declared binary values.",
            [S0, step("ReceiveVote", "n0", "n3", "v2")]),
    witness("negative-early-before-responses", "negative",
            "A process cannot decide before collecting responses.",
            [S0, step("EarlyDecide", "n0", "v0")]),
    witness("negative-early-three-votes", "negative",
            "Three equal votes are below the four-node high threshold.",
            [*three_zero, step("EarlyDecide", "n0", "v0")]),
    witness("negative-early-wrong-value", "negative",
            "The early result must be the high-threshold value.",
            [*early_zero[:-1], step("EarlyDecide", "n0", "v1")]),
    witness("negative-fallback-before-responses", "negative",
            "Fallback waits for the distinct-sender response threshold.",
            [S0, step("EnterFallback", "n0", "v0")]),
    witness("negative-fallback-two-responders", "negative",
            "Two responders are insufficient in the four-node scope.",
            [S0, R000, R030, R031,
             step("EnterFallback", "n0", "v0")]),
    witness("negative-fallback-overrides-high", "negative",
            "Fallback cannot override an enabled high-threshold decision.",
            [*early_zero[:-1], step("EnterFallback", "n0", "v0")]),
    witness("negative-fallback-wrong-unique", "negative",
            "A unique low-threshold zero cannot produce estimate one.",
            [*unique_zero_fallback[:-1],
             step("EnterFallback", "n0", "v1")]),
    witness("negative-tie-changes-proposal", "negative",
            "A low-threshold tie retains the local zero proposal.",
            [*tie_zero_fallback[:-1],
             step("EnterFallback", "n0", "v1")]),
    witness("negative-receive-after-terminal", "negative",
            "A terminal process stops collecting first-stage votes.",
            [*unique_zero_fallback,
             step("ReceiveVote", "n0", "n3", "v0")]),
    witness("negative-second-terminal", "negative",
            "A terminal process cannot decide or fall back again.",
            [*early_zero, step("EnterFallback", "n0", "v0")]),
    witness("negative-fallback-wrong-unique-one", "negative",
            "A unique low-threshold one cannot produce estimate zero.",
            [*positive[9]["steps"][:-1],
             step("EnterFallback", "n0", "v0")]),
    witness("negative-edge-fallback-with-high", "negative",
            "The singleton must take the enabled early path.",
            [step("SendVote", "n0"),
             step("ReceiveVote", "n0", "n0", "v0"),
             step("EnterFallback", "n0", "v0")], "edge"),
]

SMALL = """CONSTANTS
  Node = {n0, n1, n2, n3}
  Faulty = {n3}
  Value = {v0, v1}
  None = None
  T = 1
  MaxReceipts = 9
"""
MEDIUM = """CONSTANTS
  Node = {n0, n1, n2, n3, n4}
  Faulty = {}
  Value = {v0, v1}
  None = None
  T = 1
  MaxReceipts = 4
"""
EDGE = """CONSTANTS
  Node = {n0}
  Faulty = {}
  Value = {v0, v1}
  None = None
  T = 0
  MaxReceipts = 1
"""


def cfg(constants: str, spec: str = "Spec",
        invariants: tuple[str, ...] = ("HiddenSafety",),
        properties: tuple[str, ...] = (),
        symmetry: bool = True) -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}",
             "CONSTRAINT StateConstraint"]
    lines.extend(f"INVARIANT {name}" for name in invariants)
    lines.extend(f"PROPERTY {name}" for name in properties)
    if symmetry:
        lines.append("SYMMETRY Symmetry")
    lines.append("CHECK_DEADLOCK FALSE")
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


MUTATIONS = [
    ("weak-response-threshold", "quorum_threshold",
     "One fewer distinct responder completes collection.",
     "negative-fallback-two-responders",
     "Cardinality(Responders(p)) >= ResponseThreshold\n  /\\ HighValues(p) = {}",
     "Cardinality(Responders(p)) >= ResponseThreshold - 1\n  /\\ HighValues(p) = {}"),
    ("count-records-as-responders", "duplicate_message",
     "Equivocating records count as separate responding identities.",
     "negative-fallback-two-responders",
     "Cardinality(Responders(p)) >= ResponseThreshold\n  /\\ HighValues(p) = {}",
     "Cardinality(receivedVotes[p]) >= ResponseThreshold\n  /\\ HighValues(p) = {}"),
    ("weak-high-threshold", "quorum_threshold",
     "Three matching records decide in the four-node scope.",
     "negative-early-three-votes",
     "value \\in HighValues(p)",
     "Cardinality(VotesFor(p, value)) >= HighThreshold - 1"),
    ("strict-high-threshold", "quorum_threshold",
     "The fast path waits for one extra matching record.",
     "positive-high-threshold-zero",
     "value \\in HighValues(p)",
     "Cardinality(VotesFor(p, value)) >= HighThreshold + 1"),
    ("weak-low-threshold", "quorum_threshold",
     "One matching record is treated as a fallback majority.",
     "positive-tie-retains-zero",
     "Cardinality(VotesFor(p, value)) >= LowThreshold",
     "Cardinality(VotesFor(p, value)) >= LowThreshold - 1"),
    ("strict-low-threshold", "quorum_threshold",
     "A valid two-record fallback estimate is ignored.",
     "positive-unique-zero-fallback",
     "Cardinality(VotesFor(p, value)) >= LowThreshold",
     "Cardinality(VotesFor(p, value)) >= LowThreshold + 1"),
    ("forge-correct-vote", "fault_model_omission",
     "A receiver may invent a vote under a correct identity.",
     "negative-unsent-correct-vote",
     "/\\ sender \\in Faulty \\/ VoteOf(sender, value) \\in sentVotes",
     "/\\ TRUE"),
    ("disallow-byzantine-equivocation", "fault_model_omission",
     "A Byzantine identity may expose only one value per receiver.",
     "positive-faulty-equivocation",
     "/\\ VoteOf(sender, value) \\notin receivedVotes[receiver]",
     "/\\ ~\\E prior \\in receivedVotes[receiver] : prior.sender = sender"),
    ("fallback-ignores-fast-priority", "dropped_guard",
     "Fallback remains enabled when a high-threshold value exists.",
     "negative-fallback-overrides-high",
     "/\\ HighValues(p) = {}\n  /\\ FallbackValue(p, value)",
     "/\\ FallbackValue(p, value)"),
    ("fallback-always-proposal", "dropped_guard",
     "A unique low-threshold value never updates the estimate.",
     "positive-unique-zero-fallback",
     "/\\ FallbackValue(p, value)",
     "/\\ value = proposal[p]"),
    ("fallback-arbitrary-tie", "dropped_guard",
     "A tie may change the local estimate arbitrarily.",
     "negative-tie-changes-proposal",
     "ELSE value = proposal[p]",
     "ELSE value \\in Value"),
    ("send-arbitrary-value", "fault_model_omission",
     "A correct sender may vote for a value other than its proposal.",
     "negative-forged-correct-value",
     "sentVotes' = sentVotes \\cup {VoteOf(p, proposal[p])}",
     "sentVotes' = sentVotes \\cup\n    {VoteOf(p, CHOOSE value \\in Value : value # proposal[p])}"),
    ("omit-receive-fairness", "weakened_fairness",
     "Correct vote delivery need not progress.",
     "positive-edge-early-zero",
     "/\\ \\A receiver \\in Correct, sender \\in Correct :\n       WF_vars(ReceiveVote(receiver, sender, proposal[sender]))",
     "/\\ TRUE"),
    ("omit-completion-fairness", "weakened_fairness",
     "Enabled early and fallback completion actions may stutter forever.",
     "positive-edge-early-zero",
     "/\\ \\A p \\in Correct, value \\in Value :\n       /\\ WF_vars(EarlyDecide(p, value))\n       /\\ WF_vars(EnterFallback(p, value))",
     "/\\ TRUE"),
]


def make_configs() -> None:
    write(PRIVATE / "success-small.cfg", cfg(SMALL))
    write(PRIVATE / "success-medium.cfg", cfg(MEDIUM))
    write(PRIVATE / "success-edge.cfg",
          cfg(EDGE, properties=("HiddenLiveness",)))
    reaches = {
        "sent": ("NoSent", SMALL), "receipt": ("NoReceipt", SMALL),
        "early": ("NoEarly", SMALL), "fallback": ("NoFallback", SMALL),
        "equivocation": ("NoByzantineEquivocation", SMALL),
        "parity": ("NoParityFallback", MEDIUM),
    }
    for name, (invariant, constants) in reaches.items():
        write(PRIVATE / f"reach-{name}.cfg",
              cfg(constants, invariants=(invariant,)))
    write(PRIVATE / "liveness-candidate.cfg",
          cfg(EDGE, invariants=(), properties=("HiddenLiveness",)))
    write(PRIVATE / "liveness-required.cfg",
          cfg(EDGE, invariants=(),
              properties=("HiddenRequiredFairness",)))
    write(PRIVATE / "liveness-fair.cfg",
          cfg(EDGE, invariants=(), properties=("HiddenLiveness",)))
    write(PRIVATE / "liveness-no-fair.cfg",
          cfg(EDGE, spec="NoFairSpec", invariants=(),
              properties=("HiddenFrontEndTermination",)))
    write(PRIVATE / "liveness-no-send.cfg",
          cfg(EDGE, spec="NoSendFairSpec", invariants=(),
              properties=("HiddenFrontEndTermination",)))
    write(PRIVATE / "liveness-no-receive.cfg",
          cfg(EDGE, spec="NoReceiveFairSpec", invariants=(),
              properties=("HiddenFrontEndTermination",)))
    write(PRIVATE / "liveness-no-complete.cfg",
          cfg(EDGE, spec="NoCompleteFairSpec", invariants=(),
              properties=("HiddenFrontEndTermination",)))


def make_checks() -> None:
    checks = []

    def add(identifier: str, gate: str, config: str, expected: str,
            description: str, timeout: int = 120) -> None:
        checks.append({
            "id": identifier, "gate": gate, "module": "Check.tla",
            "config": config, "expected": expected,
            "timeout_seconds": timeout, "description": description,
        })

    add("execute-small", "execution", "success-small.cfg", "success",
        "Optimal-resilience Byzantine scope exhausts.")
    add("execute-medium", "execution", "success-medium.cfg", "success",
        "Failure-free parity scope exhausts.", 600)
    add("execute-edge", "execution", "success-edge.cfg", "success",
        "Singleton one-step scope exhausts.")
    for name in ("sent", "receipt", "early", "fallback",
                 "equivocation", "parity"):
        add(f"reach-{name}", "non_vacuity", f"reach-{name}.cfg",
            "invariant_violation", f"The {name} behavior is reachable.",
            600 if name == "parity" else 120)
    add("positive-traces", "positive_inclusion", "success-small.cfg",
        "success", "Every intended exact trace is admitted.")
    add("negative-traces", "negative_exclusion", "success-small.cfg",
        "success", "Every near-miss exact trace is excluded.")
    add("bounded-inclusion", "under_specification", "success-small.cfg",
        "success", "The candidate includes the bounded oracle basis.")
    add("bounded-exclusion", "over_specification", "success-small.cfg",
        "success", "Projected candidate behavior refines the oracle.")
    add("hidden-safety", "safety", "success-small.cfg", "success",
        "Agreement, compatibility, unanimity, validity, and evidence hold.")
    add("candidate-liveness", "liveness", "liveness-candidate.cfg",
        "success", "The candidate front end terminates with exact fairness.")
    add("required-fairness", "liveness", "liveness-required.cfg",
        "success", "The candidate entails all required fairness formulas.")
    add("fully-fair", "liveness", "liveness-fair.cfg", "success",
        "The singleton decides in one step under full fairness.")
    add("missing-all-fairness", "liveness", "liveness-no-fair.cfg",
        "temporal_violation", "Without fairness the initial send may stutter.")
    add("missing-send", "liveness", "liveness-no-send.cfg",
        "temporal_violation", "Without send fairness collection never starts.")
    add("missing-receive", "liveness", "liveness-no-receive.cfg",
        "temporal_violation", "Without delivery fairness collection may stall.")
    add("missing-complete", "liveness", "liveness-no-complete.cfg",
        "temporal_violation", "Without completion fairness an enabled fast path may stall.")
    add("robustness-medium", "robustness", "success-medium.cfg", "success",
        "The five-node even-parity scope preserves the verdict.", 600)
    add("robustness-edge", "robustness", "success-edge.cfg", "success",
        "The singleton scope preserves the verdict.")
    write(PRIVATE / "checks.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "bosco",
        "positive_trace_count": len(positive),
        "negative_trace_count": len(negative), "minimum_mutants": 12,
        "fairness_lasso_count": 7, "checks": checks,
    }, sort_keys=False, width=120))
    cases = [
        ("candidate", "candidate-liveness", "candidate fairness", True),
        ("required", "required-fairness", "required fairness", True),
        ("fully-fair", "fully-fair", "all required fairness", True),
        ("no-fair", "missing-all-fairness", "no fairness", False),
        ("no-send", "missing-send", "send fairness omitted", False),
        ("no-receive", "missing-receive", "delivery fairness omitted", False),
        ("no-complete", "missing-complete", "completion fairness omitted", False),
    ]
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "bosco",
        "cases": [{
            "case_id": cid, "check_id": check,
            "fairness_variant": variant, "expected_liveness": expected,
            "description": f"Controlled Bosco front-end lasso: {variant}.",
        } for cid, check, variant, expected in cases],
    }, sort_keys=False, width=120))


def make_mutants() -> None:
    oracle = ORACLE.read_text(encoding="utf-8")
    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    MUTANTS.mkdir(parents=True)
    metadata = []
    for identifier, kind, description, trace, old, new in MUTATIONS:
        assert old in oracle, identifier
        directory = MUTANTS / identifier
        directory.mkdir()
        write(directory / "Solution.tla", oracle.replace(old, new, 1))
        shutil.copy2(TASK / "public/small.cfg", directory / "Solution.cfg")
        write(directory / "submission.json", json.dumps({
            "schema_version": "1.0", "entry_module": "Solution",
            "configurations": ["Solution.cfg"], "mode": "tla",
            "auxiliary_files": [],
        }, indent=2) + "\n")
        metadata.append({
            "mutant_id": identifier, "kind": kind,
            "description": description, "changed_assumption": description,
            "distinguishing_witness": trace, "machine_distinguished": False,
            "audit_result_digest": None, "failed_gates": [],
        })
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "bosco",
        "mutants": metadata,
    }, sort_keys=False, width=120))


def main() -> None:
    make_configs()
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "bosco",
        "witnesses": positive + negative,
    }, sort_keys=False, width=120))
    make_checks()
    make_mutants()
    digest = hashlib.sha256(ORACLE.read_bytes()).hexdigest()
    print(f"generated {len(positive)} positive and {len(negative)} negative traces")
    print(f"generated {len(MUTATIONS)} mutants")
    print(f"oracle sha256:{digest}")


if __name__ == "__main__":
    main()
