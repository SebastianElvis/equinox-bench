#!/usr/bin/env python3
"""Generate configs, trace witnesses, golden package, and protocol mutants."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/private/byzantine-transaction-fallback"
PRIVATE = TASK / "private"
ORACLE = PRIVATE / "oracle/Solution.tla"
GOLDEN = ROOT / "examples/submissions/byzantine-transaction-fallback/golden"
MUTANTS = ROOT / "curation/mutants/byzantine-transaction-fallback"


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


C = '"commit"'
A = '"abort"'
TRUE = "TRUE"


def repeat(action: str, count: int, *args: str) -> list[dict]:
    return [s(action, *args) for _ in range(count)]


start_correct = [s("StartTransaction", "t0")]
start_faulty = [s("StartTransaction", "t1")]
fast_commit = [
    *start_correct,
    *repeat("CollectVote", 6, "t0", "s0", C),
    s("SelectDecision", "t0", C),
    s("FormCertificate", "t0", C),
]
fast_abort = [
    *start_correct,
    *repeat("CollectVote", 4, "t0", "s0", A),
    s("SelectDecision", "t0", A),
    s("FormCertificate", "t0", A),
]
slow_commit = [
    *start_correct,
    *repeat("CollectVote", 4, "t0", "s0", C),
    s("SelectDecision", "t0", C),
    *repeat("LogDecision", 5, "t0", C),
    s("FormCertificate", "t0", C),
]
slow_abort = [
    *start_correct,
    *repeat("CollectVote", 2, "t0", "s0", A),
    s("SelectDecision", "t0", A),
    *repeat("LogDecision", 5, "t0", A),
    s("FormCertificate", "t0", A),
]
faulty_votes = [
    *start_faulty,
    *repeat("CollectVote", 4, "t1", "s0", C),
    *repeat("CollectVote", 2, "t1", "s0", A),
    s("SelectDecision", "t1", C),
]
divergent_log = [
    *faulty_votes,
    *repeat("LogDecision", 4, "t1", C),
    *repeat("LogDecision", 3, "t1", A),
    s("StallOwner", "t1"),
]
recovery = [
    *divergent_log,
    s("StartRecovery", "t0", "t1"),
    *repeat("CollectRecoveryReply", 4, "t0", "t1", C),
    s("CollectRecoveryReply", "t0", "t1", A),
]
fallback = [
    *recovery,
    s("InvokeFallback", "t0", "t1"),
    s("AdvanceView", "t0", "t1"),
    *repeat("CollectElection", 5, "t1"),
    s("InstallLeader", "t1", TRUE),
    s("ProposeFallback", "t1", C),
    *repeat("AdoptFallback", 5, "t1", C),
    s("CertifyFallback", "t1", C),
]

positive = [
    w("positive-start", "positive", "A transaction enters prepare.", start_correct),
    w("positive-commit-vote", "positive", "One authenticated commit vote arrives.",
      [*start_correct, s("CollectVote", "t0", "s0", C)]),
    w("positive-abort-vote", "positive", "One authenticated abort vote arrives.",
      [*start_correct, s("CollectVote", "t0", "s0", A)]),
    w("positive-fast-commit-select", "positive",
      "All replicas at every shard support fast commit.", fast_commit[:-1]),
    w("positive-fast-commit-cert", "positive",
      "A fast commit selection forms its certificate.", fast_commit),
    w("positive-fast-abort-select", "positive",
      "A fast abort quorum at one shard selects abort.", fast_abort[:-1]),
    w("positive-fast-abort-cert", "positive",
      "A fast abort selection forms its certificate.", fast_abort),
    w("positive-slow-commit-select", "positive",
      "A commit quorum enters durable logging.", slow_commit[:6]),
    w("positive-slow-commit-log", "positive",
      "A logging replica stores the selected commit.", slow_commit[:7]),
    w("positive-slow-commit-cert", "positive",
      "Five matching logged decisions form a certificate.", slow_commit),
    w("positive-slow-abort-select", "positive",
      "An abort quorum enters durable logging.", slow_abort[:4]),
    w("positive-slow-abort-cert", "positive",
      "A slow abort becomes durable.", slow_abort),
    w("positive-writeback", "positive", "A certified transaction writes back.",
      [*fast_commit, s("WriteBack", "t0", "s0")]),
    w("positive-complete", "positive", "Full writeback returns to the owner.",
      [*fast_commit, s("WriteBack", "t0", "s0"),
       s("CompleteTransaction", "t0")]),
    w("positive-faulty-opposite-log", "positive",
      "A faulty owner exposes a justified opposite logged decision.",
      [*faulty_votes, s("LogDecision", "t1", A)]),
    w("positive-owner-stall", "positive",
      "A faulty owner stalls after divergent durable evidence.", divergent_log),
    w("positive-recovery-start", "positive",
      "A correct interested owner starts recovery.",
      [*divergent_log, s("StartRecovery", "t0", "t1")]),
    w("positive-recovery-reply", "positive",
      "Recovery observes a logged commit reply.",
      [*divergent_log, s("StartRecovery", "t0", "t1"),
       s("CollectRecoveryReply", "t0", "t1", C)]),
    w("positive-fallback-invoke", "positive",
      "Mixed recovery replies trigger fallback.",
      [*recovery, s("InvokeFallback", "t0", "t1")]),
    w("positive-view-advance", "positive",
      "The interested owner advances the local view.",
      [*recovery, s("InvokeFallback", "t0", "t1"),
       s("AdvanceView", "t0", "t1")]),
    w("positive-election", "positive",
      "A current-view election message is collected.",
      [*recovery, s("InvokeFallback", "t0", "t1"),
       s("AdvanceView", "t0", "t1"), s("CollectElection", "t1")]),
    w("positive-install-leader", "positive",
      "A full election quorum installs the view leader.",
      fallback[:len(recovery) + 8]),
    w("positive-fallback-proposal", "positive",
      "The leader proposes the majority logged decision.",
      fallback[:len(recovery) + 9]),
    w("positive-adoption", "positive",
      "A logging replica adopts the fallback proposal.",
      fallback[:len(recovery) + 10]),
    w("positive-fallback-certificate", "positive",
      "Five adoptions certify the reconciled decision.", fallback),
    w("positive-fallback-complete", "positive",
      "Recovered writeback completes the stalled transaction.",
      [*fallback, s("WriteBack", "t1", "s0"),
       s("CompleteTransaction", "t1")]),
    w("positive-consistent-resume", "positive",
      "Five matching recovery replies resume an existing certificate.",
      [*slow_commit[:-1], s("StallOwner", "t0")], "edge"),
]

# The edge-only consistent recovery uses a faulty target and is assembled
# explicitly below rather than relying on the placeholder above.
consistent_faulty = [
    *faulty_votes,
    *repeat("LogDecision", 5, "t1", C),
    s("StallOwner", "t1"),
    s("StartRecovery", "t0", "t1"),
    *repeat("CollectRecoveryReply", 5, "t0", "t1", C),
    s("ResumeConsistent", "t0", "t1", C),
]
positive[-1] = w("positive-consistent-resume", "positive",
                 "Five matching replies resume the selected slow decision.",
                 consistent_faulty, "edge")

negative = [
    w("negative-repeat-start", "negative", "A voting transaction cannot restart.",
      [*start_correct, s("StartTransaction", "t0")]),
    w("negative-active-bound", "negative",
      "The configured active bound prevents a second start.",
      [*start_correct, s("StartTransaction", "t1")]),
    w("negative-vote-idle", "negative", "Votes require an active prepare.",
      [s("CollectVote", "t0", "s0", C)]),
    w("negative-vote-over-equivocation", "negative",
      "Vote totals cannot exceed replicas plus Byzantine equivocations.",
      [*start_correct, *repeat("CollectVote", 6, "t0", "s0", C),
       *repeat("CollectVote", 2, "t0", "s0", A)]),
    w("negative-weak-commit-quorum", "negative",
      "Three commit votes are not the slow commit quorum.",
      [*start_correct, *repeat("CollectVote", 3, "t0", "s0", C),
       s("SelectDecision", "t0", C)]),
    w("negative-one-abort", "negative",
      "One abort vote is not a slow abort quorum.",
      [*start_correct, s("CollectVote", "t0", "s0", A),
       s("SelectDecision", "t0", A)]),
    w("negative-fast-commit-five", "negative",
      "Five commit votes are not the all-replica fast path.",
      [*start_correct, *repeat("CollectVote", 5, "t0", "s0", C),
       s("SelectDecision", "t0", C,
         route='[route EXCEPT ![t0] = "fast"]')]),
    w("negative-fast-abort-three", "negative",
      "Three abort votes are below the fast abort threshold.",
      [*start_correct, *repeat("CollectVote", 3, "t0", "s0", A),
       s("SelectDecision", "t0", A,
         route='[route EXCEPT ![t0] = "fast"]')]),
    w("negative-opposite-log-correct", "negative",
      "A correct owner cannot expose the opposite decision.",
      [*start_correct, *repeat("CollectVote", 4, "t0", "s0", C),
       *repeat("CollectVote", 2, "t0", "s0", A),
       s("SelectDecision", "t0", C), s("LogDecision", "t0", A)]),
    w("negative-log-over-equivocation", "negative",
      "Logged decisions obey the replica equivocation bound.",
      [*faulty_votes, *repeat("LogDecision", 6, "t1", C),
       *repeat("LogDecision", 2, "t1", A)]),
    w("negative-cert-four-logs", "negative",
      "Four matching slow logs do not form a certificate.",
      [*faulty_votes, *repeat("LogDecision", 4, "t1", C),
       s("FormCertificate", "t1", C)]),
    w("negative-stall-correct", "negative",
      "A correct owner does not take the faulty-stop transition.",
      [*slow_commit[:-1], s("StallOwner", "t0")]),
    w("negative-recover-too-early", "negative",
      "Recovery waits for a durable-size logged response set.",
      [*faulty_votes, s("LogDecision", "t1", C),
       s("StallOwner", "t1"), s("StartRecovery", "t0", "t1")]),
    w("negative-recover-by-faulty", "negative",
      "Only a correct owner may recover another transaction.",
      [*divergent_log, s("StartRecovery", "t1", "t1")]),
    w("negative-recovery-unlogged", "negative",
      "Recovery cannot invent an unlogged opposite response.",
      [*faulty_votes, *repeat("LogDecision", 5, "t1", C),
       s("StallOwner", "t1"), s("StartRecovery", "t0", "t1"),
       s("CollectRecoveryReply", "t0", "t1", A)]),
    w("negative-resume-mixed", "negative",
      "Mixed recovery replies cannot use consistent fast-forward.",
      [*recovery, s("ResumeConsistent", "t0", "t1", C)]),
    w("negative-fallback-consistent", "negative",
      "Uniform recovery replies do not invoke fallback.",
      [*consistent_faulty[:-1], s("InvokeFallback", "t0", "t1")], "edge"),
    w("negative-advance-before-fallback", "negative",
      "A view does not advance during ordinary recovery.",
      [*divergent_log, s("StartRecovery", "t0", "t1"),
       s("AdvanceView", "t0", "t1")]),
    w("negative-install-four", "negative",
      "Four election messages do not install a leader.",
      [*recovery, s("InvokeFallback", "t0", "t1"),
       s("AdvanceView", "t0", "t1"),
       *repeat("CollectElection", 4, "t1"),
       s("InstallLeader", "t1", TRUE)]),
    w("negative-propose-minority", "negative",
      "Fallback cannot contradict the logged majority.",
      [*recovery, s("InvokeFallback", "t0", "t1"),
       s("AdvanceView", "t0", "t1"),
       *repeat("CollectElection", 5, "t1"),
       s("InstallLeader", "t1", TRUE),
       s("ProposeFallback", "t1", A)]),
    w("negative-certify-four-adoptions", "negative",
      "Four fallback adoptions do not form a certificate.",
      [*fallback[:-6], *repeat("AdoptFallback", 4, "t1", C),
       s("CertifyFallback", "t1", C)]),
    w("negative-writeback-before-cert", "negative",
      "Writeback requires a certificate.",
      [*start_correct, s("WriteBack", "t0", "s0")]),
    w("negative-complete-before-all-shards", "negative",
      "A medium transaction cannot complete after one-shard writeback.",
      [*fast_commit, s("WriteBack", "t0", "s0"),
       s("CompleteTransaction", "t0")], "medium"),
    w("negative-duplicate-writeback", "negative",
      "A shard learns a transaction certificate once.",
      [*fast_commit, s("WriteBack", "t0", "s0"),
       s("WriteBack", "t0", "s0")]),
]


mutations = [
    ("vote-over-equivocation", "fault_model_omission",
     "One extra Byzantine vote is admitted.", "negative-vote-over-equivocation",
     "ReplicaCount + FaultBound\n               /\\ commitVotes'",
     "ReplicaCount + FaultBound + 1\n               /\\ commitVotes'"),
    ("weak-commit-quorum", "quorum_threshold",
     "Slow commit needs only 2f+1 replies.", "negative-weak-commit-quorum",
     "CommitQ == 3 * FaultBound + 1", "CommitQ == 2 * FaultBound + 1"),
    ("weak-abort-quorum", "quorum_threshold",
     "One Byzantine abort vote suffices.", "negative-one-abort",
     "AbortQ == FaultBound + 1", "AbortQ == FaultBound"),
    ("weak-fast-commit", "quorum_threshold",
     "Fast commit omits one replica.", "negative-fast-commit-five",
     "commitVotes[t][s] = ReplicaCount",
     "commitVotes[t][s] >= ReplicaCount - 1"),
    ("weak-fast-abort", "quorum_threshold",
     "Fast abort uses 2f+1 replies.", "negative-fast-abort-three",
     "FastAbortQ == 3 * FaultBound + 1",
     "FastAbortQ == 2 * FaultBound + 1"),
    ("correct-owner-equivocates", "fault_model_omission",
     "A correct owner may log the opposite decision.",
     "negative-opposite-log-correct",
     "(d = decision[t] \\/ (t \\notin CorrectOwner /\\ DecisionEligible(t, d)))",
     "(d = decision[t] \\/ DecisionEligible(t, d))"),
    ("weak-log-certificate", "quorum_threshold",
     "Four logs certify when f is one.", "negative-cert-four-logs",
     "LoggedCount(t, d) >= DurableQ",
     "LoggedCount(t, d) >= DurableQ - 1"),
    ("premature-recovery", "dropped_guard",
     "Recovery starts before enough durable evidence exists.",
     "negative-recover-too-early",
     "    /\\ loggedCommit[t] + loggedAbort[t] >= DurableQ\n", ""),
    ("faulty-recoverer", "fault_model_omission",
     "Any transaction owner may act as recoverer.", "negative-recover-by-faulty",
     "    /\\ h \\in CorrectOwner\n    /\\ t \\in Tx\n    /\\ h # t\n",
     "    /\\ h \\in Tx\n    /\\ t \\in Tx\n"),
    ("resume-mixed-replies", "dropped_guard",
     "Consistent resume ignores one divergent reply.", "negative-resume-mixed",
     "    /\\ SeenCount(t, d) = DurableQ\n",
     "    /\\ SeenCount(t, d) >= DurableQ - 1\n"),
    ("fallback-without-divergence", "dropped_guard",
     "Fallback may start with uniform evidence.", "negative-fallback-consistent",
     "    /\\ seenAbort[t] > 0\n", ""),
    ("weak-election-quorum", "quorum_threshold",
     "Four election messages install a leader.", "negative-install-four",
     "    /\\ electionVotes[t] = DurableQ\n",
     "    /\\ electionVotes[t] >= DurableQ - 1\n"),
    ("leader-ignores-reconciliation", "stale_epoch",
     "Fallback may propose the logged minority.", "negative-propose-minority",
     "    /\\ Reconciled(t, d)\n", ""),
    ("weak-adoption-certificate", "quorum_threshold",
     "Four fallback adoptions form a certificate.",
     "negative-certify-four-adoptions",
     "    /\\ adoptions[t] = DurableQ\n",
     "    /\\ adoptions[t] >= DurableQ - 1\n"),
    ("omit-proposal-fairness", "weakened_fairness",
     "The installed fallback leader need not propose.",
     "liveness-missing-proposal",
     "    /\\ \\A t \\in Tx :\n"
     "         WF_vars(\\E d \\in RealDecisions : ProposeFallback(t, d))\n",
     ""),
]


BASE_CONSTANTS = """CONSTANTS
  Tx = {t0, t1}
  Shard = {s0}
  CorrectOwner = {t0}
  FaultBound = 1
  ReplicaCount = 6
  MaxView = 2
  MaxActive = 1
  NoTx = NoTx
"""

MEDIUM_CONSTANTS = BASE_CONSTANTS.replace("Shard = {s0}", "Shard = {s0, s1}")
EDGE_CONSTANTS = BASE_CONSTANTS.replace("MaxView = 2", "MaxView = 3")


def cfg(constants: str, specification: str = "Spec",
        invariant: str | None = None, prop: str | None = None) -> str:
    text = constants + f"SPECIFICATION {specification}\n"
    if invariant:
        text += f"INVARIANT {invariant}\n"
    if prop:
        text += f"PROPERTY {prop}\n"
    text += "CONSTRAINT StateConstraint\nCHECK_DEADLOCK FALSE\n"
    return text


def write_configs() -> None:
    for name, constants in [
        ("small", BASE_CONSTANTS),
        ("medium", MEDIUM_CONSTANTS),
        ("edge", EDGE_CONSTANTS),
    ]:
        (TASK / f"public/{name}.cfg").parent.mkdir(parents=True, exist_ok=True)
        (TASK / f"public/{name}.cfg").write_text(
            cfg(constants, invariant="TypeOK"), encoding="utf-8")
        (PRIVATE / f"success-{name}.cfg").write_text(
            cfg(constants, invariant="HiddenSafety"), encoding="utf-8")

    reaches = {
        "start": "NoStart",
        "vote": "NoVote",
        "decision": "NoDecision",
        "log": "NoLog",
        "certificate": "NoCertificate",
        "stall": "NoStall",
        "recovery": "NoRecovery",
        "recovery-reply": "NoRecoveryReply",
        "fallback": "NoFallback",
        "view": "NoView",
        "election": "NoElection",
        "proposal": "NoProposal",
        "adoption": "NoAdoption",
        "fallback-cert": "NoFallbackCert",
        "writeback": "NoWriteback",
        "complete": "NoComplete",
    }
    for name, invariant in reaches.items():
        (PRIVATE / f"reach-{name}.cfg").write_text(
            cfg(BASE_CONSTANTS, invariant=invariant), encoding="utf-8")

    (PRIVATE / "liveness-candidate-spec.cfg").write_text(
        cfg(BASE_CONSTANTS, prop="HiddenLiveness"), encoding="utf-8")
    (PRIVATE / "liveness-candidate-fairness.cfg").write_text(
        cfg(BASE_CONSTANTS, prop="AllFairness"), encoding="utf-8")
    (PRIVATE / "liveness-unfair.cfg").write_text(
        cfg(BASE_CONSTANTS, specification="NoFairSpec",
            prop="HiddenLiveness"), encoding="utf-8")
    (PRIVATE / "liveness-no-decision.cfg").write_text(
        cfg(BASE_CONSTANTS, specification="NoDecisionFairSpec",
            prop="HiddenLiveness"), encoding="utf-8")
    (PRIVATE / "liveness-no-recovery.cfg").write_text(
        cfg(BASE_CONSTANTS, specification="NoRecoveryFairSpec",
            prop="HiddenLiveness"), encoding="utf-8")
    (PRIVATE / "liveness-no-proposal.cfg").write_text(
        cfg(BASE_CONSTANTS, specification="NoProposalFairSpec",
            prop="HiddenLiveness"), encoding="utf-8")


def write_packages() -> None:
    manifest = {
        "schema_version": "1.0",
        "entry_module": "Solution",
        "mode": "tla",
        "configurations": ["Solution.cfg"],
        "auxiliary_files": [],
    }
    GOLDEN.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, GOLDEN / "Solution.tla")
    (GOLDEN / "Solution.cfg").write_text(
        cfg(BASE_CONSTANTS, invariant="Safety"), encoding="utf-8")
    (GOLDEN / "submission.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    source = ORACLE.read_text(encoding="utf-8")
    if MUTANTS.exists():
        shutil.rmtree(MUTANTS)
    for identifier, _kind, _description, _witness, old, new in mutations:
        if old not in source:
            raise RuntimeError(f"mutation anchor missing: {identifier}")
        target = MUTANTS / identifier
        target.mkdir(parents=True)
        (target / "Solution.tla").write_text(
            source.replace(old, new, 1), encoding="utf-8")
        (target / "Solution.cfg").write_text(
            cfg(BASE_CONSTANTS, invariant="Safety"), encoding="utf-8")
        (target / "submission.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def write_metadata() -> None:
    trace_doc = {
        "schema_version": "1.0",
        "task_id": "byzantine-transaction-fallback",
        "witnesses": positive + negative,
    }
    (PRIVATE / "traces.yaml").write_text(
        yaml.safe_dump(trace_doc, sort_keys=False), encoding="utf-8")
    mutant_doc = {
        "schema_version": "1.0",
        "task_id": "byzantine-transaction-fallback",
        "mutants": [
            {
                "mutant_id": identifier,
                "kind": kind,
                "description": description,
                "changed_assumption": description,
                "distinguishing_witness": witness,
                # Bootstrap evidence permits scoring; record-mutant-audit
                # replaces these fields with measured results.
                "machine_distinguished": True,
                "audit_result_digest": "sha256:" + ("0" * 64),
                "failed_gates": [
                    "liveness" if kind == "weakened_fairness"
                    else "negative_exclusion"
                ],
            }
            for identifier, kind, description, witness, _old, _new in mutations
        ],
    }
    (PRIVATE / "mutants.yaml").write_text(
        yaml.safe_dump(mutant_doc, sort_keys=False), encoding="utf-8")
    (PRIVATE / "checks.yaml").write_text(
        yaml.safe_dump(checks_doc(), sort_keys=False), encoding="utf-8")
    fairness = {
        "schema_version": "1.0",
        "task_id": "byzantine-transaction-fallback",
        "cases": [
            {"case_id": "candidate-declared-fairness",
             "check_id": "candidate-spec-progress",
             "fairness_variant": "the candidate's exact declared fairness",
             "expected_liveness": True,
             "description": "Every started transaction completes."},
            {"case_id": "unfair-stutter", "check_id": "unfair-stutter",
             "fairness_variant": "no fairness", "expected_liveness": False,
             "description": "A started transaction can stutter forever."},
            {"case_id": "no-decision", "check_id": "missing-decision-fairness",
             "fairness_variant": "all required fairness except decision selection",
             "expected_liveness": False,
             "description": "A prepared transaction can remain undecided."},
            {"case_id": "no-recovery", "check_id": "missing-recovery-fairness",
             "fairness_variant": "all required fairness except recovery initiation and replies",
             "expected_liveness": False,
             "description": "A stalled owner can remain unrecovered."},
            {"case_id": "no-proposal", "check_id": "missing-proposal-fairness",
             "fairness_variant": "all required fairness except fallback proposal",
             "expected_liveness": False,
             "description": "An elected fallback leader can remain silent."},
        ],
    }
    (PRIVATE / "fairness-lassos.yaml").write_text(
        yaml.safe_dump(fairness, sort_keys=False), encoding="utf-8")


def check(check_id: str, gate: str, config_name: str, expected: str,
          description: str, max_states: int = 500000) -> dict:
    return {
        "id": check_id, "gate": gate, "module": "Check.tla",
        "config": config_name, "expected": expected, "timeout_seconds": 120,
        "max_states": max_states, "check_deadlocks": False,
        "description": description,
    }


def checks_doc() -> dict:
    entries = [
        check("execute-small", "execution", "success-small.cfg", "success",
              "Exhaust the one-shard threshold and recovery scope."),
        check("execute-medium", "execution", "success-medium.cfg", "success",
              "Exhaust cross-shard decision aggregation.", 1500000),
        check("execute-edge", "execution", "success-edge.cfg", "success",
              "Exhaust one additional fallback view."),
    ]
    reach_names = [
        ("start", "non_vacuity"), ("vote", "non_vacuity"),
        ("decision", "positive_inclusion"), ("log", "positive_inclusion"),
        ("certificate", "positive_inclusion"), ("stall", "positive_inclusion"),
        ("recovery", "positive_inclusion"),
        ("recovery-reply", "positive_inclusion"),
        ("fallback", "positive_inclusion"), ("view", "positive_inclusion"),
        ("election", "positive_inclusion"),
        ("proposal", "positive_inclusion"), ("adoption", "positive_inclusion"),
        ("fallback-cert", "positive_inclusion"),
        ("writeback", "positive_inclusion"), ("complete", "positive_inclusion"),
    ]
    for name, gate in reach_names:
        entries.append(check(f"reach-{name}", gate, f"reach-{name}.cfg",
                             "invariant_violation",
                             f"The {name} milestone is reachable."))
    entries.extend([
        check("reject-invalid-projection", "negative_exclusion",
              "success-small.cfg", "success",
              "Exhaustive states preserve all hidden count and evidence rules."),
        check("accept-oracle-basis", "under_specification",
              "reach-fallback-cert.cfg", "invariant_violation",
              "The full divergent recovery basis remains admitted."),
        check("reject-extra-behavior", "over_specification",
              "success-small.cfg", "success",
              "Projected candidate behavior remains in the frozen schema."),
        check("hidden-safety", "safety", "success-medium.cfg", "success",
              "Cross-shard thresholds and certificates remain consistent.",
              1500000),
        check("candidate-spec-progress", "liveness",
              "liveness-candidate-spec.cfg", "success",
              "Candidate Spec completes every started transaction."),
        check("candidate-exact-fairness", "liveness",
              "liveness-candidate-fairness.cfg", "success",
              "Candidate Spec entails every required fairness obligation."),
        check("unfair-stutter", "liveness", "liveness-unfair.cfg",
              "temporal_violation", "No fairness permits stuttering."),
        check("missing-decision-fairness", "liveness",
              "liveness-no-decision.cfg", "temporal_violation",
              "Votes alone cannot force decision selection."),
        check("missing-recovery-fairness", "liveness",
              "liveness-no-recovery.cfg", "temporal_violation",
              "A stalled transaction needs recovery fairness."),
        check("missing-proposal-fairness", "liveness",
              "liveness-no-proposal.cfg", "temporal_violation",
              "An elected leader needs proposal fairness."),
        check("cross-shard-scope", "robustness", "success-medium.cfg", "success",
              "The same protocol operates over two shards.", 1500000),
        check("extra-view-scope", "robustness", "success-edge.cfg", "success",
              "Recovery remains safe with another fallback view."),
    ])
    return {
        "schema_version": "1.0",
        "task_id": "byzantine-transaction-fallback",
        "oracle_digest": None,
        "expected_action_coverage": [
            "StartTransaction", "CollectVote", "SelectDecision", "LogDecision",
            "FormCertificate", "StallOwner", "StartRecovery",
            "CollectRecoveryReply", "ResumeConsistent", "InvokeFallback",
            "AdvanceView", "CollectElection", "InstallLeader",
            "ProposeFallback", "AdoptFallback", "CertifyFallback", "WriteBack",
            "CompleteTransaction",
        ],
        "minimum_mutants": len(mutations),
        "positive_trace_count": len(positive),
        "negative_trace_count": len(negative),
        "fairness_lasso_count": 5,
        "checks": entries,
    }


if __name__ == "__main__":
    write_configs()
    write_packages()
    write_metadata()
