#!/usr/bin/env python3
"""Generate the unaudited trace corpus and concrete mutants for scored-001."""

from pathlib import Path
import shutil

import yaml

HERE = Path(__file__).resolve().parent
TASK_ROOT = HERE.parent
REPO = TASK_ROOT.parents[2]
TASK_ID = "scored-001"


def step(action, *arguments, post=None):
    return {"action": action, "arguments": list(arguments), "post": post or {}}


def witness(identifier, kind, description, steps, config="small"):
    return {
        "witness_id": identifier,
        "kind": kind,
        "description": description,
        "steps": steps,
        "config": config,
        "machine_validated": False,
        "audit_result_digest": None,
    }


def fast(thread="p0", obj="o0", none="none0"):
    return [
        step("BeginProtect", thread, obj, none),
        step("FastRetry", thread),
        step("FastSucceed", thread),
    ]


def publish_small(thread="p0", other="p1", obj="o0", none="none0"):
    return [
        step("BeginProtect", thread, obj, none),
        step("FastRetry", thread),
        step("AdvanceEra", other),
        step("FastRetry", thread),
        step("PublishRequest", thread),
    ]


def publish_medium():
    return [
        step("BeginProtect", "a0", "x0", "nil0"),
        step("FastRetry", "a0"),
        step("AdvanceEra", "b0"),
        step("FastRetry", "a0"),
        step("PublishRequest", "a0"),
    ]


positive = [
    witness("positive-allocate", "positive", "Allocation stamps a free object with the current era.",
            [step("Allocate", "p0", "o0", post={"life": '[obj \\in Obj |-> "live"]', "birthEra": "[obj \\in Obj |-> 1]"})]),
    witness("positive-begin-protect", "positive", "A live object can enter the bounded fast path.",
            [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0", post={"phase": '[thread \\in Proc |-> IF thread = p0 THEN "fast" ELSE "idle"]'})]),
    witness("positive-fast-refresh", "positive", "The first changed-era observation publishes a normal reservation.",
            [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0"),
             step("FastRetry", "p0", post={"reservationEra": "[thread \\in Proc |-> IF thread = p0 THEN 1 ELSE 0]", "attempts": "[thread \\in Proc |-> IF thread = p0 THEN 1 ELSE 0]"})]),
    witness("positive-fast-success", "positive", "A stable normal reservation protects the live object.",
            [step("Allocate", "p0", "o0")] + fast()[:-1] +
            [step("FastSucceed", "p0", post={"held": "[thread \\in Proc |-> IF thread = p0 THEN {o0} ELSE {}]", "completed": "[thread \\in Proc |-> IF thread = p0 THEN 1 ELSE 0]"})]),
    witness("positive-clear", "positive", "Clearing releases the normal reservation and protected set.",
            [step("Allocate", "p0", "o0")] + fast() +
            [step("Clear", "p0", post={"reservationEra": "[thread \\in Proc |-> 0]", "held": "[thread \\in Proc |-> {}]"})]),
    witness("positive-era-advance", "positive", "An interference-free era advance increments the bounded era.",
            [step("AdvanceEra", "p1", post={"globalEra": "2"})]),
    witness("positive-publish", "positive", "Two changed observations publish a tagged slow request.",
            [step("Allocate", "p0", "o0")] + publish_small()[:-1] +
            [step("PublishRequest", "p0", post={"phase": '[thread \\in Proc |-> IF thread = p0 THEN "pending" ELSE "idle"]', "startCount": "1"})]),
    witness("positive-slow-retry", "positive", "A request published after another era change refreshes its normal reservation.",
            [step("Allocate", "a0", "x0"), step("BeginProtect", "a0", "x0", "nil0"),
             step("FastRetry", "a0"), step("AdvanceEra", "b0"), step("FastRetry", "a0"),
             step("AdvanceEra", "b0"), step("PublishRequest", "a0"),
             step("SlowRetry", "a0", post={"observedEra": "[thread \\in Proc |-> IF thread = a0 THEN 3 ELSE 0]"})], "medium"),
    witness("positive-self-complete", "positive", "A stable pending requester completes its own tagged cycle.",
            [step("Allocate", "p0", "o0")] + publish_small() +
            [step("SelfComplete", "p0", post={"endCount": "1", "reservationTag": "[thread \\in Proc |-> IF thread = p0 THEN 1 ELSE 0]"})]),
    witness("positive-begin-help", "positive", "A distinct helper publishes parent and handoff reservations.",
            [step("Allocate", "p0", "o0")] + publish_small() +
            [step("BeginHelp", "p1", "p0", post={"helping": "[thread \\in Proc |-> IF thread = p1 THEN p0 ELSE none0]", "handoffGuard": "[thread \\in Proc |-> IF thread = p1 THEN 2 ELSE 0]"})]),
    witness("positive-complete-help", "positive", "A helper publishes a stable tagged result.",
            [step("Allocate", "p0", "o0")] + publish_small() +
            [step("BeginHelp", "p1", "p0"), step("CompleteHelp", "p1", post={"resultReady": "[thread \\in Proc |-> thread = p0]", "reservationTag": "[thread \\in Proc |-> IF thread = p0 THEN 1 ELSE 0]"})]),
    witness("positive-consume-help", "positive", "The requester consumes the helper result and closes the slow cycle.",
            [step("Allocate", "p0", "o0")] + publish_small() +
            [step("BeginHelp", "p1", "p0"), step("CompleteHelp", "p1"), step("ConsumeResult", "p0", post={"endCount": "1", "held": "[thread \\in Proc |-> IF thread = p0 THEN {o0} ELSE {}]"})]),
    witness("positive-end-help", "positive", "A helper clears both special reservations after completion.",
            [step("Allocate", "p0", "o0")] + publish_small() +
            [step("BeginHelp", "p1", "p0"), step("CompleteHelp", "p1"), step("EndHelp", "p1", post={"parentGuard": "[thread \\in Proc |-> 0]", "handoffGuard": "[thread \\in Proc |-> 0]"})]),
    witness("positive-retry-help", "positive", "An active helper refreshes its handoff reservation after a later era advance.",
            [step("Allocate", "a0", "x0")] + publish_medium() +
            [step("BeginHelp", "b0", "a0"), step("SelfComplete", "a0"), step("AdvanceEra", "a0"),
             step("RetryHelp", "b0", post={"helperObservedEra": "[thread \\in Proc |-> IF thread = b0 THEN 3 ELSE 0]", "handoffGuard": "[thread \\in Proc |-> IF thread = b0 THEN 3 ELSE 0]"})], "medium"),
    witness("positive-retire-held", "positive", "Retirement is admitted while another thread still protects the object.",
            [step("Allocate", "p0", "o0")] + fast() +
            [step("Retire", "p1", "o0", post={"life": '[obj \\in Obj |-> "retired"]', "owner": "[obj \\in Obj |-> p1]"})]),
    witness("positive-begin-scan", "positive", "The retire-list owner snapshots the end counter before cleanup.",
            [step("Allocate", "p0", "o0"), step("Retire", "p0", "o0"),
             step("BeginScan", "p0", "o0", post={"scanPhase": '[thread \\in Proc |-> IF thread = p0 THEN "normal" ELSE "idle"]'})]),
    witness("positive-first-scan-blocked", "positive", "A normal reservation overlapping the lifespan makes the first scan fail.",
            [step("Allocate", "p0", "o0")] + fast() + [step("Retire", "p1", "o0"), step("BeginScan", "p1", "o0"),
             step("FirstScan", "p1", post={"firstClear": "[thread \\in Proc |-> FALSE]"})]),
    witness("positive-read-scan-start", "positive", "Cleanup samples the start counter after the first reservation pass.",
            [step("Allocate", "p0", "o0"), step("Retire", "p0", "o0"), step("BeginScan", "p0", "o0"),
             step("FirstScan", "p0"), step("ReadScanStart", "p0", post={"scanPhase": '[thread \\in Proc |-> IF thread = p0 THEN "second" ELSE "idle"]'})]),
    witness("positive-finish-reclaim", "positive", "An unprotected retired object passes the ordered cleanup.",
            [step("Allocate", "p0", "o0"), step("Retire", "p0", "o0"), step("BeginScan", "p0", "o0"),
             step("FirstScan", "p0"), step("ReadScanStart", "p0"),
             step("FinishScan", "p0", post={"life": '[obj \\in Obj |-> "reclaimed"]'})]),
    witness("positive-second-pass", "positive", "A newly published cycle between counter snapshots forces the second pass.",
            [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0"),
             step("BeginProtect", "p1", "o0", "none0"), step("FastRetry", "p0"), step("FastRetry", "p1"),
             step("AdvanceEra", "p0"), step("FastRetry", "p0"), step("FastRetry", "p1"),
             step("PublishRequest", "p0"), step("Retire", "p0", "o0"), step("BeginScan", "p0", "o0"),
             step("FirstScan", "p0"), step("PublishRequest", "p1"),
             step("ReadScanStart", "p0", post={"scanEnd": "[thread \\in Proc |-> 0]", "scanStart": "[thread \\in Proc |-> IF thread = p0 THEN 2 ELSE 0]"}),
             step("FinishScan", "p0", post={"life": '[obj \\in Obj |-> "retired"]'})]),
]


negative = [
    witness("negative-allocate-used", "negative", "An allocated object cannot be allocated again.", [step("Allocate", "p0", "o0"), step("Allocate", "p1", "o0")]),
    witness("negative-protect-free", "negative", "Protection cannot begin for a free object.", [step("BeginProtect", "p0", "o0", "none0")]),
    witness("negative-parent-not-held", "negative", "A non-None parent must already be held.", [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "o0")]),
    witness("negative-fast-success-before-refresh", "negative", "A fresh zero reservation is not stable in era one.", [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0"), step("FastSucceed", "p0")]),
    witness("negative-fast-retry-stable", "negative", "FastRetry requires an era mismatch.",
            [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0"),
             step("FastRetry", "p0"), step("FastRetry", "p0")]),
    witness("negative-publish-before-bound", "negative", "A request cannot publish before exhausting bounded attempts.", [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0"), step("PublishRequest", "p0")]),
    witness("negative-advance-pending", "negative", "Era advance cannot pass a visible pending request.",
            [step("Allocate", "a0", "x0")] + publish_medium() + [step("AdvanceEra", "b0")], "medium"),
    witness("negative-self-complete-stale", "negative", "Self completion requires the observed era to be stable.",
            [step("Allocate", "a0", "x0"), step("BeginProtect", "a0", "x0", "nil0"), step("FastRetry", "a0"),
             step("AdvanceEra", "b0"), step("FastRetry", "a0"), step("AdvanceEra", "b0"), step("PublishRequest", "a0"), step("SelfComplete", "a0")], "medium"),
    witness("negative-help-self", "negative", "A requester cannot help itself.", [step("Allocate", "p0", "o0")] + publish_small() + [step("BeginHelp", "p0", "p0")]),
    witness("negative-help-nonpending", "negative", "A helper cannot select an idle target.", [step("BeginHelp", "p1", "p0")]),
    witness("negative-complete-without-help", "negative", "Helper completion requires an active help record.", [step("CompleteHelp", "p1")]),
    witness("negative-retry-help-stable", "negative", "A helper cannot retry when its sampled era is unchanged.", [step("Allocate", "p0", "o0")] + publish_small() + [step("BeginHelp", "p1", "p0"), step("RetryHelp", "p1")]),
    witness("negative-consume-not-ready", "negative", "A pending requester cannot consume an unavailable result.", [step("Allocate", "p0", "o0")] + publish_small() + [step("ConsumeResult", "p0")]),
    witness("negative-clear-fast", "negative", "Clear is reserved for the protected phase.", [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0"), step("Clear", "p0")]),
    witness("negative-retire-twice", "negative", "A retired object cannot be retired again.", [step("Allocate", "p0", "o0"), step("Retire", "p0", "o0"), step("Retire", "p1", "o0")]),
    witness("negative-scan-live", "negative", "Cleanup cannot begin on a live object.", [step("Allocate", "p0", "o0"), step("BeginScan", "p0", "o0")]),
    witness("negative-scan-wrong-owner", "negative", "Only the recorded retire-list owner may scan.", [step("Allocate", "p0", "o0"), step("Retire", "p0", "o0"), step("BeginScan", "p1", "o0")]),
    witness("negative-reclaim-held", "negative", "A conflicting normal reservation prevents reclamation.",
            [step("Allocate", "p0", "o0")] + fast() + [step("Retire", "p1", "o0"), step("BeginScan", "p1", "o0"),
             step("FirstScan", "p1"), step("ReadScanStart", "p1"), step("FinishScan", "p1", post={"life": '[obj \\in Obj |-> "reclaimed"]'})]),
    witness("negative-helper-returns-retired", "negative", "A helper returns None if retirement wins before its stable read.",
            [step("Allocate", "p0", "o0")] + publish_small() + [step("BeginHelp", "p1", "p0"), step("Retire", "p1", "o0"),
             step("CompleteHelp", "p1", post={"resultObj": "[thread \\in Proc |-> IF thread = p0 THEN o0 ELSE none0]"})]),
    witness("negative-fast-returns-retired", "negative", "A fast read returns None if retirement wins before completion.",
            [step("Allocate", "p0", "o0"), step("BeginProtect", "p0", "o0", "none0"), step("FastRetry", "p0"),
             step("Retire", "p1", "o0"), step("FastSucceed", "p0", post={"resultObj": "[thread \\in Proc |-> IF thread = p0 THEN o0 ELSE none0]"})]),
]


mutant_specs = [
    ("advance-with-pending", "dropped_guard", "Era advance ignores a published pending request.", "negative-advance-pending"),
    ("allow-self-help", "dropped_guard", "A requester may occupy its own helper slot.", "negative-help-self"),
    ("omit-parent-guard", "invalid_reclamation", "BeginHelp omits the parent allocation-era reservation.", "positive-begin-help"),
    ("omit-handoff-guard", "invalid_reclamation", "BeginHelp omits the handoff-era reservation.", "positive-begin-help"),
    ("helper-returns-retired", "stale_epoch", "CompleteHelp returns an identity that retirement already removed.", "negative-helper-returns-retired"),
    ("fast-returns-retired", "stale_epoch", "FastSucceed returns an identity that retirement already removed.", "negative-fast-returns-retired"),
    ("skip-normal-scan", "invalid_reclamation", "The first cleanup pass ignores normal and parent reservations.", "negative-reclaim-held"),
    ("consume-no-end-count", "missing_acknowledgement", "ConsumeResult does not close the start/end handshake.", "positive-consume-help"),
    ("publish-no-start-count", "missing_acknowledgement", "PublishRequest does not open the start/end handshake.", "positive-publish"),
    ("retire-exclusive-endpoint", "invalid_reclamation", "Retirement excludes the current era from the object lifespan.", "positive-retire-held"),
    ("clear-keeps-held", "invalid_reclamation", "Clear drops the era but retains protected identities.", "positive-clear"),
    ("omit-self-complete-fairness", "weakened_fairness", "A lone pending requester has no weak-fairness obligation to self-complete.", "positive-self-complete"),
    ("retire-blocks-held", "invalid_reclamation", "Retirement is incorrectly blocked while any thread protects the object.", "positive-retire-held"),
]


traces = {"schema_version": "1.0", "task_id": TASK_ID, "witnesses": positive + negative}
mutants = {
    "schema_version": "1.0",
    "task_id": TASK_ID,
    "mutants": [
        {
            "mutant_id": identifier,
            "kind": kind,
            "description": description,
            "changed_assumption": description,
            "distinguishing_witness": trace,
            "machine_distinguished": False,
            "audit_result_digest": None,
            "failed_gates": [],
        }
        for identifier, kind, description, trace in mutant_specs
    ],
}

(HERE / "traces.yaml").write_text(yaml.safe_dump(traces, sort_keys=False, width=120), encoding="utf-8")
(HERE / "mutants.yaml").write_text(yaml.safe_dump(mutants, sort_keys=False, width=120), encoding="utf-8")

oracle = (HERE / "oracle/Solution.tla").read_text(encoding="utf-8")
mutant_root = REPO / "curation/mutants" / TASK_ID
mutant_root.mkdir(parents=True, exist_ok=True)


def replace_once(text, old, new):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"expected one replacement, found {count}: {old[:70]!r}")
    return text.replace(old, new, 1)


def replace_nth(text, old, new, occurrence):
    starts = []
    pos = 0
    while True:
        pos = text.find(old, pos)
        if pos < 0:
            break
        starts.append(pos)
        pos += len(old)
    if len(starts) <= occurrence:
        raise RuntimeError(f"missing occurrence {occurrence} of {old[:70]!r}")
    pos = starts[occurrence]
    return text[:pos] + new + text[pos + len(old):]


for identifier, _, _, _ in mutant_specs:
    text = oracle
    if identifier == "advance-with-pending":
        text = replace_once(text, '/\\ \\A target \\in Proc : phase[target] # "pending"', "/\\ TRUE")
    elif identifier == "allow-self-help":
        text = replace_once(text, "/\\ target \\in Proc \\ {helper}", "/\\ target \\in Proc")
    elif identifier == "omit-parent-guard":
        text = replace_once(text, "![helper] = requestParentEra[target]", "![helper] = 0")
    elif identifier == "omit-handoff-guard":
        text = replace_nth(text, "![helper] = globalEra", "![helper] = 0", 0)
    elif identifier == "helper-returns-retired":
        old = 'IF life[requested[target]] = "live"\n                           THEN requested[target] ELSE None'
        text = replace_once(text, old, "requested[target]")
    elif identifier == "fast-returns-retired":
        old = 'IF life[requested[thread]] = "live"\n                     THEN requested[thread] ELSE None'
        text = replace_nth(text, old, "requested[thread]", 0)
    elif identifier == "skip-normal-scan":
        old = "![thread] = NormalAndParentClear(scanObj[thread])"
        text = replace_once(text, old, "![thread] = TRUE")
    elif identifier == "consume-no-end-count":
        text = replace_nth(text, "/\\ endCount' = endCount + 1", "/\\ endCount' = endCount", 1)
    elif identifier == "publish-no-start-count":
        text = replace_once(text, "/\\ startCount' = startCount + 1", "/\\ startCount' = startCount")
    elif identifier == "retire-exclusive-endpoint":
        text = replace_once(text, "![obj] = globalEra]\n    /\\ owner' =", "![obj] = globalEra - 1]\n    /\\ owner' =")
    elif identifier == "clear-keeps-held":
        text = replace_once(text, "/\\ held' = [held EXCEPT ![thread] = {}]", "/\\ held' = held")
    elif identifier == "omit-self-complete-fairness":
        text = replace_once(text, "/\\ WF_vars(SelfComplete(thread))", "/\\ TRUE")
    elif identifier == "retire-blocks-held":
        text = replace_once(
            text,
            '/\\ life[obj] = "live"\n    /\\ life\' =',
            '/\\ life[obj] = "live"\n'
            '    /\\ \\A holder \\in Proc : obj \\notin held[holder]\n'
            '    /\\ life\' =',
        )

    destination = mutant_root / identifier
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    (destination / "Solution.tla").write_text(text, encoding="utf-8")
    shutil.copy2(HERE / "oracle/Solution.cfg", destination / "Solution.cfg")
    shutil.copy2(HERE / "oracle/submission.json", destination / "submission.json")
