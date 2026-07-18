#!/usr/bin/env python3
"""Generate the frozen witness corpus, checker configs, and source mutants."""
from __future__ import annotations

import shutil
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/private/helped-faa-wait-free-queue"
GOLDEN = ROOT / "examples/submissions/helped-faa-wait-free-queue/golden"
MUTANTS = ROOT / "curation/mutants/helped-faa-wait-free-queue"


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


begin_enq = [s("BeginEnqueue", "t0", "v0")]
reserve_enq = [*begin_enq, s("ReserveEnqueue", "t0")]
fast_enq = [*reserve_enq, s("PublishFast", "t0")]
begin_deq_after_enq = [*fast_enq, s("BeginDequeue", "t1")]
reserve_deq_after_enq = [*begin_deq_after_enq, s("ReserveDequeue", "t1")]
fast_take = [*reserve_deq_after_enq, s("TakeFast", "t1")]
empty = [s("BeginDequeue", "t0"), s("ReserveDequeue", "t0"),
         s("ObserveEmpty", "t0")]
slow_enq_prefix = [
    *empty,
    s("BeginEnqueue", "t1", "v0"),
    s("ReserveEnqueue", "t1"),
    s("AnnounceSlow", "t1"),
]
slow_enq_claim = [*slow_enq_prefix, s("ClaimRequest", "t0", "t1")]
slow_enq_reserved = [*slow_enq_claim, s("HelpReserve", "t0", "t1")]
slow_enq_installed = [*slow_enq_reserved, s("HelpInstall", "t0", "t1")]
slow_enq_done = [
    *slow_enq_installed,
    s("HelpComplete", "t0", "t1",
      cellValue="[cellValue EXCEPT ![2] = v0]",
      reqResult="[reqResult EXCEPT ![t1] = OkResult]"),
]
slow_enq_finished = [*slow_enq_done, s("FinishHelped", "t1")]

slow_deq_prefix = [
    s("BeginEnqueue", "t0", "v0"),
    s("ReserveEnqueue", "t0"),
    s("BeginDequeue", "t1"),
    s("ReserveDequeue", "t1"),
    s("AnnounceSlow", "t1"),
]
slow_deq_claim = [*slow_deq_prefix, s("ClaimRequest", "t0", "t1")]
slow_deq_reserved = [*slow_deq_claim, s("HelpReserve", "t0", "t1")]
slow_deq_installed = [*slow_deq_reserved, s("HelpInstall", "t0", "t1")]
slow_deq_done = [
    *slow_deq_installed,
    s("HelpComplete", "t0", "t1",
      cellValue="[cellValue EXCEPT ![2] = SkippedCell]",
      reqResult="[reqResult EXCEPT ![t1] = EmptyResult]"),
]

retry_edge = [
    s("BeginDequeue", "t0"), s("ReserveDequeue", "t0"),
    s("ObserveEmpty", "t0"),
    s("BeginEnqueue", "t1", "v0"), s("ReserveEnqueue", "t1"),
    s("RetryFast", "t1"), s("ReserveEnqueue", "t1"),
    s("PublishFast", "t1"),
]

help_retry_edge = [
    s("BeginDequeue", "t0"), s("ReserveDequeue", "t0"),
    s("ObserveEmpty", "t0"),
    s("BeginDequeue", "t2"), s("ReserveDequeue", "t2"),
    s("ObserveEmpty", "t2"),
    s("BeginEnqueue", "t1", "v0"), s("ReserveEnqueue", "t1"),
    s("RetryFast", "t1"), s("ReserveEnqueue", "t1"),
    s("AnnounceSlow", "t1"),
    s("BeginDequeue", "t3"), s("ReserveDequeue", "t3"),
    s("ObserveEmpty", "t3"),
    s("ClaimRequest", "t0", "t1"),
    s("HelpReserve", "t0", "t1"),
    s("HelpRetry", "t0", "t1"),
]

positive = [
    w("positive-begin-enqueue", "positive", "An idle thread begins an enqueue.", begin_enq),
    w("positive-reserve-enqueue", "positive", "FAA reserves the first enqueue cell.", reserve_enq),
    w("positive-fast-enqueue", "positive", "A vacant cell accepts a fast enqueue.", fast_enq),
    w("positive-begin-dequeue", "positive", "A second thread starts a dequeue.", begin_deq_after_enq),
    w("positive-reserve-dequeue", "positive", "FAA reserves the matching dequeue cell.", reserve_deq_after_enq),
    w("positive-fast-take", "positive", "The earliest value is taken on the fast path.", fast_take),
    w("positive-empty-return", "positive", "A dequeue proves an unreserved cell empty.", empty),
    w("positive-slow-enqueue-announce", "positive", "A skipped enqueue ticket forces request publication.", slow_enq_prefix),
    w("positive-slow-enqueue-claim", "positive", "A peer claims the published enqueue request.", slow_enq_claim),
    w("positive-slow-enqueue-reserve", "positive", "The helper reserves a replacement enqueue cell.", slow_enq_reserved),
    w("positive-slow-enqueue-install", "positive", "The request pointer is installed in its cell.", slow_enq_installed),
    w("positive-slow-enqueue-complete", "positive", "A helper deposits the requester's exact value.", slow_enq_done),
    w("positive-slow-enqueue-return", "positive", "The requester returns the helper result.", slow_enq_finished),
    w("positive-slow-dequeue-announce", "positive", "An in-flight producer forces a dequeue request.", slow_deq_prefix),
    w("positive-slow-dequeue-claim", "positive", "A helper claims the dequeue request.", slow_deq_claim),
    w("positive-slow-dequeue-reserve", "positive", "The helper advances the dequeue index.", slow_deq_reserved),
    w("positive-slow-dequeue-install", "positive", "The dequeue request is installed.", slow_deq_installed),
    w("positive-slow-dequeue-empty", "positive", "The installed request proves its later cell empty.", slow_deq_done),
    w("positive-slow-dequeue-return", "positive", "The helped empty result returns.",
      [*slow_deq_done, s("FinishHelped", "t1")]),
    w("positive-different-helper", "positive", "A third thread may act as helper.",
      [*slow_enq_prefix, s("ClaimRequest", "t2", "t1"),
       s("HelpReserve", "t2", "t1")], "medium"),
    w("positive-fast-retry", "positive", "Configured patience permits a second fast ticket.",
      retry_edge[:-1], "edge"),
    w("positive-fast-after-retry", "positive", "The retry succeeds in a later cell.",
      retry_edge, "edge"),
    w("positive-helper-retries-cell", "positive",
      "A helper abandons a replacement cell already made unusable.",
      help_retry_edge, "edge"),
]

out_of_order = [
    s("BeginEnqueue", "t0", "v0"), s("ReserveEnqueue", "t0"),
    s("BeginEnqueue", "t1", "v1"), s("ReserveEnqueue", "t1"),
    s("PublishFast", "t1"),
    s("BeginDequeue", "t2"), s("ReserveDequeue", "t2"),
    s("RetryFast", "t2"), s("ReserveDequeue", "t2"),
    s("TakeFast", "t2"),
]

negative = [
    w("negative-second-begin", "negative", "A started thread cannot begin again.",
      [*begin_enq, s("BeginDequeue", "t0")]),
    w("negative-wrong-reserve-kind", "negative", "A dequeue cannot use the enqueue index.",
      [s("BeginDequeue", "t0"), s("ReserveEnqueue", "t0")]),
    w("negative-publish-before-reserve", "negative", "Publishing requires a positive ticket.",
      [*begin_enq, s("PublishFast", "t0")]),
    w("negative-take-empty", "negative", "A vacant cell cannot be returned as a value.",
      [s("BeginDequeue", "t0"), s("ReserveDequeue", "t0"), s("TakeFast", "t0")]),
    w("negative-empty-after-enqueue-reserved", "negative",
      "An enqueue reservation prevents an empty proof.",
      [s("BeginEnqueue", "t0", "v0"), s("ReserveEnqueue", "t0"),
       s("BeginDequeue", "t1"), s("ReserveDequeue", "t1"),
       s("ObserveEmpty", "t1")]),
    w("negative-retry-while-success-enabled", "negative",
      "A vacant enqueue cell must not be abandoned.",
      [*reserve_enq, s("RetryFast", "t0")]),
    w("negative-announce-before-limit", "negative",
      "A blocked operation must consume configured patience first.",
      [s("BeginDequeue", "t0"), s("ReserveDequeue", "t0"),
       s("ObserveEmpty", "t0"), s("BeginEnqueue", "t1", "v0"),
       s("ReserveEnqueue", "t1"), s("AnnounceSlow", "t1")], "edge"),
    w("negative-claim-inactive", "negative", "Inactive requests cannot be claimed.",
      [s("BeginEnqueue", "t0", "v0"), s("ClaimRequest", "t0", "t1")]),
    w("negative-double-claim", "negative", "A request has one recorded helper.",
      [*slow_enq_claim, s("ClaimRequest", "t1", "t1")]),
    w("negative-reserve-by-wrong-helper", "negative",
      "Only the recorded helper may reserve.",
      [*slow_enq_claim, s("HelpReserve", "t1", "t1")]),
    w("negative-install-skipped-cell", "negative",
      "A slow enqueue cannot install in a permanently skipped replacement cell.",
      [*help_retry_edge[:-1], s("HelpInstall", "t0", "t1")], "edge"),
    w("negative-retry-usable-cell", "negative",
      "A vacant slow enqueue cell cannot be abandoned.",
      [*slow_enq_reserved, s("HelpRetry", "t0", "t1")]),
    w("negative-complete-before-install", "negative",
      "Slow completion requires the installed request pointer.",
      [*slow_enq_reserved, s("HelpComplete", "t0", "t1")]),
    w("negative-finish-before-done", "negative",
      "A requester cannot return before helper completion.",
      [*slow_enq_installed, s("FinishHelped", "t1")]),
    w("negative-second-finish", "negative", "Completion is appended exactly once.",
      [*slow_enq_finished, s("FinishHelped", "t1")]),
    w("negative-out-of-order-take", "negative",
      "A later value cannot pass an unsettled earlier cell.", out_of_order, "edge"),
    w("negative-observe-published", "negative", "A published value is not empty.",
      [*fast_enq, s("BeginDequeue", "t1"), s("ReserveDequeue", "t1"),
       s("ObserveEmpty", "t1")]),
    w("negative-publish-skipped", "negative", "A skipped cell is permanently unusable.",
      [*empty, s("BeginEnqueue", "t1", "v0"), s("ReserveEnqueue", "t1"),
       s("PublishFast", "t1")]),
    w("negative-help-reserve-before-claim", "negative",
      "An announced request has no helper authority yet.",
      [*slow_enq_prefix, s("HelpReserve", "t0", "t1")]),
    w("negative-help-complete-wrong-helper", "negative",
      "A non-owner helper cannot complete an installed request.",
      [*slow_enq_installed, s("HelpComplete", "t1", "t1")]),
    w("negative-help-retry-installed", "negative",
      "An installed request cannot return to reservation.",
      [*slow_enq_installed, s("HelpRetry", "t0", "t1")]),
    w("negative-help-reserve-installed", "negative",
      "An installed request cannot reserve another cell.",
      [*slow_deq_installed, s("HelpReserve", "t0", "t1")]),
]


mutations = [
    ("publish-skipped-cell", "dropped_guard",
     "Fast enqueue treats a permanently skipped cell as vacant.",
     "negative-publish-skipped",
     '/\\ cellValue[ticket[p]] = EmptyCell\n    /\\ cellValue\' =',
     '/\\ cellValue[ticket[p]] \\in {EmptyCell, SkippedCell}\n    /\\ cellValue\' ='),
    ("take-out-of-order", "dropped_guard",
     "Fast dequeue ignores unsettled lower cells.",
     "negative-out-of-order-take",
     '    /\\ EarlierSettled(ticket[p])\n    /\\ cellTaken\' =',
     '    /\\ cellTaken\' ='),
    ("empty-despite-reservation", "split_atomic_action",
     "A dequeue returns empty despite an in-flight enqueue reservation.",
     "negative-empty-after-enqueue-reserved",
     '    /\\ enqIndex <= ticket[p]\n    /\\ cellValue\' =',
     '    /\\ cellValue\' ='),
    ("retry-while-success-enabled", "dropped_guard",
     "A fast operation may abandon a usable cell.",
     "negative-retry-while-success-enabled",
     '    /\\ FastBlocked(p)\n    /\\ retries[p] < RetryLimit',
     '    /\\ phase[p] = "trying"\n    /\\ retries[p] <= RetryLimit'),
    ("announce-before-patience", "dropped_guard",
     "Slow-path publication may occur before patience is exhausted.",
     "negative-announce-before-limit",
     '    /\\ retries[p] = RetryLimit\n    /\\ phase\' =',
     '    /\\ retries[p] <= RetryLimit\n    /\\ phase\' ='),
    ("double-claim-request", "dropped_guard",
     "A second helper may replace the recorded helper.",
     "negative-double-claim",
     '    /\\ reqStage[p] = "announced"\n    /\\ claimedBy[p] = NoThread',
     '    /\\ reqStage[p] \\in {"announced", "claimed"}'),
    ("reserve-by-nonhelper", "dropped_guard",
     "Any thread may reserve on behalf of a claimed request.",
     "negative-reserve-by-wrong-helper",
     '    /\\ claimedBy[p] = h\n    /\\ reqStage[p] = "claimed"',
     '    /\\ claimedBy[p] \\in Thread\n    /\\ reqStage[p] = "claimed"'),
    ("install-skipped-cell", "dropped_guard",
     "A slow enqueue request may install in a permanently skipped cell.",
     "negative-install-skipped-cell",
     '          THEN /\\ cellValue[reqTicket[p]] = EmptyCell\n'
     '               /\\ cellEnqReq[reqTicket[p]] \\in {NoThread, p}',
     '          THEN /\\ cellValue[reqTicket[p]] \\in {EmptyCell, SkippedCell}\n'
     '               /\\ cellEnqReq[reqTicket[p]] \\in {NoThread, p}'),
    ("retry-usable-cell", "dropped_guard",
     "A helper may abandon a usable reserved cell.",
     "negative-retry-usable-cell",
     '    /\\ SlowCellUnusable(p)\n    /\\ reqStage\' =',
     '    /\\ reqStage\' ='),
    ("finish-before-done", "dropped_guard",
     "A waiting requester returns an uncompleted request.",
     "negative-finish-before-done",
     '    /\\ reqStage[p] = "done"\n    /\\ output\' =',
     '    /\\ reqStage[p] \\in {"installed", "done"}\n'
     '    /\\ output\' ='),
    ("repeat-finish", "duplicate_message",
     "A completed request can append a second completion.",
     "negative-second-finish",
     '    /\\ phase[p] = "waiting"\n    /\\ reqStage[p] = "done"',
     '    /\\ phase[p] \\in {"waiting", "complete"}\n'
     '    /\\ reqStage[p] = "done"'),
    ("omit-claim-fairness", "weakened_fairness",
     "Published requests need not be claimed.", "no-claim",
     '    /\\ \\A p \\in Thread : WF_vars(ClaimSome(p))\n', ''),
    ("omit-completion-fairness", "weakened_fairness",
     "Installed requests need not be completed.", "no-complete",
     '    /\\ \\A p \\in Thread : WF_vars(HelpCompleteSome(p))\n', ''),
]


CONSTANTS = """CONSTANTS
  Thread = {threads}
  Value = {values}
  MaxTicket = {tickets}
  RetryLimit = {retry}
  MaxActive = {active}
  NoValue = NoValue
  EmptyResult = EmptyResult
  OkResult = OkResult
  EmptyCell = EmptyCell
  SkippedCell = SkippedCell
  NoThread = NoThread
"""


def cfg(name: str) -> str:
    if name == "small":
        return CONSTANTS.format(threads="{t0, t1}", values="{v0, v1}",
                                tickets=4, retry=0, active=2)
    if name == "medium":
        return CONSTANTS.format(threads="{t0, t1, t2}", values="{v0, v1}",
                                tickets=5, retry=0, active=2)
    return CONSTANTS.format(threads="{t0, t1, t2, t3}", values="{v0, v1}",
                            tickets=5, retry=1, active=2)


def write_cfg(name: str, body: str, scope: str = "small") -> None:
    (TASK / "private" / name).write_text(
        cfg(scope) + body + "CONSTRAINT StateConstraint\nCHECK_DEADLOCK FALSE\n",
        encoding="utf-8")


def main() -> None:
    (TASK / "private/traces.yaml").write_text(
        yaml.safe_dump({
            "schema_version": "1.0",
            "task_id": TASK.name,
            "witnesses": positive + negative,
        }, sort_keys=False, width=120),
        encoding="utf-8",
    )

    text = (GOLDEN / "Solution.tla").read_text(encoding="utf-8")
    records = []
    for identifier, kind, description, witness, old, new in mutations:
        count = text.count(old)
        if count != 1:
            raise RuntimeError(f"{identifier}: mutation target count {count}")
        destination = MUTANTS / identifier
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "Solution.tla").write_text(
            text.replace(old, new, 1), encoding="utf-8")
        shutil.copy2(GOLDEN / "Solution.cfg", destination / "Solution.cfg")
        shutil.copy2(GOLDEN / "submission.json", destination / "submission.json")
        records.append({
            "mutant_id": identifier,
            "kind": kind,
            "description": description,
            "changed_assumption": description,
            "distinguishing_witness": witness,
            # Bootstrap values let the harness score the generated submissions.
            # record-mutant-audit replaces them with measured evidence.
            "machine_distinguished": True,
            "audit_result_digest": "sha256:" + ("0" * 64),
            "failed_gates": [
                "liveness" if kind == "weakened_fairness"
                else "negative_exclusion"
            ],
        })
    (TASK / "private/mutants.yaml").write_text(
        yaml.safe_dump({
            "schema_version": "1.0",
            "task_id": TASK.name,
            "mutants": records,
        }, sort_keys=False, width=120),
        encoding="utf-8",
    )

    for scope in ("small", "medium", "edge"):
        write_cfg(f"success-{scope}.cfg",
                  "SPECIFICATION Spec\nINVARIANTS TypeOK HiddenSafety\n", scope)
    reach = {
        "reach-begin.cfg": "NoBegin",
        "reach-reservation.cfg": "NoReservation",
        "reach-fast-publish.cfg": "NoFastPublish",
        "reach-fast-take.cfg": "NoFastTake",
        "reach-empty.cfg": "NoEmptyReturn",
        "reach-announcement.cfg": "NoAnnouncement",
        "reach-claim.cfg": "NoClaim",
        "reach-help-reserve.cfg": "NoHelpReserve",
        "reach-install.cfg": "NoInstall",
        "reach-help-done.cfg": "NoHelpDone",
        "reach-help-return.cfg": "NoHelpReturn",
    }
    for name, invariant in reach.items():
        write_cfg(name, f"SPECIFICATION Spec\nINVARIANT {invariant}\n")
    write_cfg("liveness-candidate-spec.cfg",
              "SPECIFICATION Spec\nPROPERTY HiddenLiveness\n")
    write_cfg("liveness-candidate-fairness.cfg",
              "SPECIFICATION Spec\nPROPERTY HiddenRequiredFairness\n")
    write_cfg("liveness-unfair.cfg",
              "SPECIFICATION NoFairSpec\nPROPERTY HiddenLiveness\n")
    write_cfg("liveness-no-claim.cfg",
              "SPECIFICATION NoClaimFairSpec\nPROPERTY HiddenLiveness\n")
    write_cfg("liveness-no-complete.cfg",
              "SPECIFICATION NoCompleteFairSpec\nPROPERTY HiddenLiveness\n")
    write_cfg("liveness-no-finish.cfg",
              "SPECIFICATION NoFinishFairSpec\nPROPERTY HiddenLiveness\n")

    checks = []
    for scope in ("small", "medium", "edge"):
        checks.append({
            "id": f"execute-{scope}", "gate": "execution",
            "module": "Check.tla", "config": f"success-{scope}.cfg",
            "expected": "success", "timeout_seconds": 120,
            "max_states": 500000, "check_deadlocks": False,
            "description": f"Exhaust the {scope} fast/slow helping scope.",
        })
    checks.extend([
        {"id": "reach-begin", "gate": "non_vacuity", "module": "Check.tla",
         "config": "reach-begin.cfg", "expected": "invariant_violation",
         "timeout_seconds": 120, "check_deadlocks": False,
         "description": "An operation can begin."},
        {"id": "reach-reservation", "gate": "non_vacuity", "module": "Check.tla",
         "config": "reach-reservation.cfg", "expected": "invariant_violation",
         "timeout_seconds": 120, "check_deadlocks": False,
         "description": "FAA reservation is reachable."},
    ])
    for stem, description in [
        ("fast-publish", "Fast enqueue publication is reachable."),
        ("fast-take", "Fast dequeue consumption is reachable."),
        ("empty", "A justified empty return is reachable."),
        ("announcement", "Slow-path request publication is reachable."),
        ("claim", "Request claiming is reachable."),
        ("help-reserve", "Helping reservation is reachable."),
        ("install", "Per-cell request installation is reachable."),
        ("help-done", "Helper completion is reachable."),
        ("help-return", "The requester can return a helper result."),
    ]:
        checks.append({
            "id": f"reach-{stem}", "gate": "positive_inclusion",
            "module": "Check.tla", "config": f"reach-{stem}.cfg",
            "expected": "invariant_violation", "timeout_seconds": 120,
            "check_deadlocks": False, "description": description,
        })
    checks.extend([
        {"id": "reject-invalid-projection", "gate": "negative_exclusion",
         "module": "Check.tla", "config": "success-small.cfg",
         "expected": "success", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "Exhaustive states preserve ticket, request, and FIFO evidence."},
        {"id": "accept-oracle-basis", "gate": "under_specification",
         "module": "Check.tla", "config": "reach-help-return.cfg",
         "expected": "invariant_violation", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "The complete helping path remains admitted."},
        {"id": "reject-extra-behavior", "gate": "over_specification",
         "module": "Check.tla", "config": "success-small.cfg",
         "expected": "success", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "Projected behaviors satisfy the frozen hidden schema."},
        {"id": "hidden-safety", "gate": "safety", "module": "Check.tla",
         "config": "success-medium.cfg", "expected": "success",
         "timeout_seconds": 120, "check_deadlocks": False,
         "description": "FIFO settlement and helper ownership hold exhaustively."},
        {"id": "candidate-spec-progress", "gate": "liveness",
         "module": "Check.tla", "config": "liveness-candidate-spec.cfg",
         "expected": "success", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "Candidate Spec completes every started operation."},
        {"id": "candidate-exact-fairness", "gate": "liveness",
         "module": "Check.tla", "config": "liveness-candidate-fairness.cfg",
         "expected": "success", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "Candidate Spec entails every stated fairness obligation."},
        {"id": "unfair-stutter", "gate": "liveness",
         "module": "Check.tla", "config": "liveness-unfair.cfg",
         "expected": "temporal_violation", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "No fairness permits a started operation to stall."},
        {"id": "missing-claim-fairness", "gate": "liveness",
         "module": "Check.tla", "config": "liveness-no-claim.cfg",
         "expected": "temporal_violation", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "Published requests can starve without claim fairness."},
        {"id": "missing-complete-fairness", "gate": "liveness",
         "module": "Check.tla", "config": "liveness-no-complete.cfg",
         "expected": "temporal_violation", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "Installed requests can starve without completion fairness."},
        {"id": "missing-finish-fairness", "gate": "liveness",
         "module": "Check.tla", "config": "liveness-no-finish.cfg",
         "expected": "temporal_violation", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "A done request can wait forever without return fairness."},
        {"id": "three-thread-helping", "gate": "robustness",
         "module": "Check.tla", "config": "success-medium.cfg",
         "expected": "success", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "A third thread may help either requester."},
        {"id": "retry-scope", "gate": "robustness",
         "module": "Check.tla", "config": "success-edge.cfg",
         "expected": "success", "timeout_seconds": 120,
         "check_deadlocks": False,
         "description": "One fast retry preserves the protocol invariants."},
    ])
    (TASK / "private/checks.yaml").write_text(
        yaml.safe_dump({
            "schema_version": "1.0", "task_id": TASK.name,
            "oracle_digest": None,
            "expected_action_coverage": [
                "BeginEnqueue", "BeginDequeue", "ReserveEnqueue",
                "ReserveDequeue", "PublishFast", "TakeFast", "ObserveEmpty",
                "RetryFast", "AnnounceSlow", "ClaimRequest", "HelpReserve",
                "HelpInstall", "HelpRetry", "HelpComplete", "FinishHelped",
            ],
            "minimum_mutants": len(mutations),
            "positive_trace_count": len(positive),
            "negative_trace_count": len(negative),
            "fairness_lasso_count": 5,
            "checks": checks,
        }, sort_keys=False, width=120),
        encoding="utf-8",
    )
    (TASK / "private/fairness-lassos.yaml").write_text(
        yaml.safe_dump({
            "schema_version": "1.0", "task_id": TASK.name,
            "cases": [
                {"case_id": "candidate-declared-fairness",
                 "check_id": "candidate-spec-progress",
                 "fairness_variant": "the candidate's exact declared fairness",
                 "expected_liveness": True,
                 "description": "Every started operation completes."},
                {"case_id": "unfair-stutter", "check_id": "unfair-stutter",
                 "fairness_variant": "no fairness",
                 "expected_liveness": False,
                 "description": "A started operation can stutter forever."},
                {"case_id": "no-claim", "check_id": "missing-claim-fairness",
                 "fairness_variant": "all required fairness except request claiming",
                 "expected_liveness": False,
                 "description": "A published request can remain unclaimed."},
                {"case_id": "no-complete", "check_id": "missing-complete-fairness",
                 "fairness_variant": "all required fairness except helper completion",
                 "expected_liveness": False,
                 "description": "An installed request can remain incomplete."},
                {"case_id": "no-finish", "check_id": "missing-finish-fairness",
                 "fairness_variant": "all required fairness except requester return",
                 "expected_liveness": False,
                 "description": "A requester can wait forever after its result is ready."},
            ],
        }, sort_keys=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
