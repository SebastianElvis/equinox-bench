#!/usr/bin/env python3
"""Generate trace manifests and mechanically derived semantic mutants."""

import argparse
import shutil
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TASK = "tso-fenced-owner-thief-deque"


def step(action, *arguments, post=None):
    return {"action": action, "arguments": list(arguments), "post": post or {}}


def push(value="x0", owner="owner0"):
    return [
        step("BeginPush", value),
        step("BufferPushSlot"),
        step("BufferPushBottom"),
        step("Flush", owner),
        step("Flush", owner),
        step("FinishPush"),
    ]


def pop(owner="owner0"):
    return [
        step("BeginPop"),
        step("BufferPopBottom"),
        step("Flush", owner),
        step("PassPopFence"),
        step("ReadPopTop"),
        step("ClaimPop"),
        step("FinishPop"),
    ]


def steal(thief="thief0"):
    return [
        step("BeginSteal", thief),
        step("ReadStealTop", thief),
        step("ReadStealBottom", thief),
        step("ReadStealItem", thief),
        step("ClaimSteal", thief),
        step("FinishSteal", thief),
    ]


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


one_push = push()
last_pop_prefix = [
    step("BeginPop"),
    step("BufferPopBottom"),
    step("Flush", "owner0"),
    step("PassPopFence"),
    step("ReadPopTop"),
]
steal_prefix = [
    step("BeginSteal", "thief0"),
    step("ReadStealTop", "thief0"),
    step("ReadStealBottom", "thief0"),
    step("ReadStealItem", "thief0"),
]

positive = [
    witness("positive-begin-push", "positive", "Owner reserves a push value.", [step("BeginPush", "x0", post={"pending": "x0"})]),
    witness("positive-owner-sees-prior-thief-win", "positive", "Owner returns empty when a thief wins before the owner's top load.", one_push + steal_prefix + [step("BeginPop"), step("BufferPopBottom"), step("Flush", "owner0"), step("PassPopFence"), step("ClaimSteal", "thief0"), step("ReadPopTop"), step("ClaimPop", post={"result": "[result EXCEPT ![owner0] = Empty]", "memTop": "1", "memBottom": "1"})]),
    witness("positive-slot-flush", "positive", "The oldest slot record flushes before publication.", one_push[:3] + [step("Flush", "owner0", post={"memSlots": "[memSlots EXCEPT ![0] = x0]", "memBottom": "0"})]),
    witness("positive-push-fifo-pair", "positive", "Slot and bottom stores coexist in FIFO order.", one_push[:3], config="small"),
    witness("positive-bottom-after-early-slot-flush", "positive", "Bottom may be buffered after the slot store already drained.", [step("BeginPush", "x0"), step("BufferPushSlot"), step("Flush", "owner0"), step("BufferPushBottom")]),
    witness("positive-publication-flush", "positive", "The second flush publishes the already visible slot.", one_push[:4] + [step("Flush", "owner0", post={"memBottom": "1", "contents": "<<x0>>"})]),
    witness("positive-finish-push", "positive", "Push completes only after its publication drains.", one_push[:-1] + [step("FinishPush", post={"pushes": "1", "pending": "None"})]),
    witness("positive-empty-pop", "positive", "After a prior removal leaves sticky observations, the next empty pop overwrites them with the exact current top/bottom/None snapshot.", push("a0", "owner0") + pop("owner0") + [step("BeginPop"), step("BufferPopBottom", post={"result": "[result EXCEPT ![owner0] = Empty]", "savedTop": "[savedTop EXCEPT ![owner0] = memTop]", "savedBottom": "[savedBottom EXCEPT ![owner0] = memBottom]", "savedItem": "[savedItem EXCEPT ![owner0] = None]"}), step("FinishPop")], config="medium"),
    witness("positive-pop-decrement-buffered", "positive", "A nonempty pop buffers the bottom decrement.", one_push + [step("BeginPop"), step("BufferPopBottom")]),
    witness("positive-pop-decrement-flush", "positive", "The decrement becomes visible while the reserved item remains logical.", one_push + [step("BeginPop"), step("BufferPopBottom"), step("Flush", "owner0", post={"memBottom": "0", "contents": "<<x0>>"})]),
    witness("positive-pop-fence", "positive", "Owner passes a full fence after the decrement drains.", one_push + last_pop_prefix[:4]),
    witness("positive-owner-last-win", "positive", "Owner atomically claims and normalizes the only item.", one_push + last_pop_prefix + [step("ClaimPop", post={"memTop": "1", "memBottom": "1", "contents": "<<>>", "result": "[result EXCEPT ![owner0] = x0]"})]),
    witness("positive-empty-steal", "positive", "TSO orders a thief's top load before its empty bottom load.", [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0"), step("FinishSteal", "thief0")]),
    witness("positive-steal-ordered-loads", "positive", "A thief reaches bottom only after saving top.", one_push + steal_prefix[:3]),
    witness("positive-steal-success", "positive", "A thief CAS-claims the oldest published item.", one_push + steal_prefix + [step("ClaimSteal", "thief0", post={"memTop": "1", "contents": "<<>>", "result": "[result EXCEPT ![thief0] = x0]"})]),
    witness("positive-thief-wins-last", "positive", "Thief wins after the owner's decrement becomes visible.", one_push + steal_prefix[:4] + last_pop_prefix + steal_prefix[4:] + [step("ClaimSteal", "thief0", post={"memTop": "1", "memBottom": "0", "contents": "<<>>"})]),
    witness("positive-owner-loses-last", "positive", "Owner detects the thief's CAS and normalizes bottom.", one_push + steal_prefix[:4] + last_pop_prefix + steal_prefix[4:] + [step("ClaimSteal", "thief0"), step("ClaimPop", post={"memTop": "1", "memBottom": "1", "result": "[result EXCEPT ![owner0] = Empty]"})]),
    witness("positive-multi-pop", "positive", "Owner removes the newest of two items without advancing top.", push("a0", "owner0") + push("b0", "owner0") + pop("owner0")[:-1], config="medium"),
    witness("positive-circular-reuse", "positive", "Monotone indices reuse a circular cell after removal.", push("a0", "owner0") + pop("owner0") + push("b0", "owner0"), config="medium"),
    witness("positive-two-thieves-stale-loss", "positive", "Two thieves may race; the stale saved top loses.", push("q0", "beta0") + [step("BeginSteal", "alpha0"), step("BeginSteal", "gamma0"), step("ReadStealTop", "alpha0"), step("ReadStealTop", "gamma0"), step("ReadStealBottom", "alpha0"), step("ReadStealBottom", "gamma0"), step("ReadStealItem", "alpha0"), step("ReadStealItem", "gamma0"), step("ClaimSteal", "alpha0"), step("ClaimSteal", "gamma0", post={"result": "[result EXCEPT ![gamma0] = Empty]"})], config="edge"),
]

negative = [
    witness("negative-slot-without-begin", "negative", "A slot store cannot be buffered from idle.", [step("BufferPushSlot")]),
    witness("negative-bottom-without-slot", "negative", "Bottom publication cannot be buffered before the slot store.", [step("BeginPush", "x0"), step("BufferPushBottom")]),
    witness("negative-owner-claims-after-prior-steal", "negative", "Owner cannot claim an item when its top load already observes the thief's win.", one_push + steal_prefix + [step("BeginPop"), step("BufferPopBottom"), step("Flush", "owner0"), step("PassPopFence"), step("ClaimSteal", "thief0"), step("ReadPopTop"), step("ClaimPop", post={"result": "[result EXCEPT ![owner0] = x0]"})]),
    witness("negative-finish-before-publication-flush", "negative", "Push cannot finish with bottom still buffered.", one_push[:4] + [step("FinishPush")]),
    witness("negative-flush-empty", "negative", "An empty TSO buffer cannot flush.", [step("Flush", "owner0")]),
    witness("negative-flush-other-core", "negative", "A thief cannot flush the owner's buffered slot.", [step("BeginPush", "x0"), step("BufferPushSlot"), step("Flush", "thief0")]),
    witness("negative-publication-overtakes-slot", "negative", "Bottom cannot become visible while the slot remains buffered.", [step("BeginPush", "x0"), step("BufferPushSlot", post={"memBottom": "1"})]),
    witness("negative-pop-read-before-drain", "negative", "Owner cannot read top while the decrement remains buffered.", one_push + [step("BeginPop"), step("BufferPopBottom"), step("ReadPopTop")]),
    witness("negative-pop-fence-before-drain", "negative", "Owner cannot pass the pop fence before the decrement flushes.", one_push + [step("BeginPop"), step("BufferPopBottom"), step("PassPopFence")]),
    witness("negative-pop-claim-before-top", "negative", "Owner cannot claim before saving top and item.", one_push + [step("BeginPop"), step("BufferPopBottom"), step("Flush", "owner0"), step("PassPopFence"), step("ClaimPop")]),
    witness("negative-owner-double-last", "negative", "Owner cannot also return the last item after a thief wins.", one_push + steal_prefix[:4] + last_pop_prefix + steal_prefix[4:] + [step("ClaimSteal", "thief0"), step("ClaimPop", post={"result": "[result EXCEPT ![owner0] = x0]"})]),
    witness("negative-owner-steals", "negative", "The distinguished owner cannot begin a steal.", [step("BeginSteal", "owner0")]),
    witness("negative-thief-bottom-before-top", "negative", "Thief cannot read bottom before top.", [step("BeginSteal", "thief0"), step("ReadStealBottom", "thief0")]),
    witness("negative-thief-top-twice", "negative", "Thief cannot repeat its top load instead of advancing to bottom.", [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealTop", "thief0")]),
    witness("negative-thief-item-before-bottom", "negative", "Thief cannot read a cell before a nonempty bottom snapshot.", one_push + [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealItem", "thief0")]),
    witness("negative-thief-claim-before-item", "negative", "Thief cannot claim before reading the circular cell.", one_push + [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0"), step("ClaimSteal", "thief0")]),
    witness("negative-stale-thief-succeeds", "negative", "A second thief cannot succeed with a stale saved top.", push("q0", "beta0") + [step("BeginSteal", "alpha0"), step("BeginSteal", "gamma0"), step("ReadStealTop", "alpha0"), step("ReadStealTop", "gamma0"), step("ReadStealBottom", "alpha0"), step("ReadStealBottom", "gamma0"), step("ReadStealItem", "alpha0"), step("ReadStealItem", "gamma0"), step("ClaimSteal", "alpha0"), step("ClaimSteal", "gamma0", post={"result": "[result EXCEPT ![gamma0] = q0]"})], config="edge"),
    witness("negative-steal-no-top-advance", "negative", "A successful steal must advance global top.", one_push + steal_prefix + [step("ClaimSteal", "thief0", post={"memTop": "0", "result": "[result EXCEPT ![thief0] = x0]"})]),
    witness("negative-multipop-advances-top", "negative", "A two-item owner pop must leave top unchanged.", push("a0", "owner0") + push("b0", "owner0") + pop("owner0")[:-2] + [step("ClaimPop", post={"memTop": "1"})], config="medium"),
    witness("negative-extra-steal-reservation", "negative", "At most MaxOps thief attempts can begin.", [step("BeginSteal", "alpha0"), step("BeginSteal", "gamma0"), step("ReadStealTop", "alpha0"), step("ReadStealBottom", "alpha0"), step("FinishSteal", "alpha0"), step("BeginSteal", "alpha0")], config="edge"),
]

traces = {"schema_version": "1.0", "task_id": TASK, "witnesses": positive + negative}

mutant_specs = [
    ("bottom-without-slot", "reordered_memory_operation", "Bottom publication is allowed before the slot store.", "negative-bottom-without-slot"),
    ("bottom-requires-pending-slot", "reordered_memory_operation", "Bottom publication deadlocks if the slot record flushed early.", "positive-bottom-after-early-slot-flush"),
    ("finish-before-publication", "reordered_memory_operation", "Push completes while bottom is buffered.", "negative-finish-before-publication-flush"),
    ("flush-newest-first", "reordered_memory_operation", "Flush applies the newest rather than oldest record.", "negative-publication-overtakes-slot"),
    ("pop-fence-nondraining", "reordered_memory_operation", "Pop fence ignores its buffered decrement.", "negative-pop-fence-before-drain"),
    ("pop-read-before-fence", "reordered_memory_operation", "Owner reads top before the pop fence.", "negative-pop-read-before-drain"),
    ("steal-repeat-top", "reordered_memory_operation", "Thief may repeat its top load instead of advancing.", "negative-thief-top-twice"),
    ("steal-item-before-bottom", "reordered_memory_operation", "Thief reads a cell without a nonempty bottom snapshot.", "negative-thief-item-before-bottom"),
    ("steal-without-top-cas", "dropped_guard", "Thief claim ignores saved-top equality.", "negative-stale-thief-succeeds"),
    ("multipop-advances-top", "split_atomic_action", "Multi-item owner pop incorrectly advances top.", "negative-multipop-advances-top"),
    ("owner-double-last", "dropped_guard", "Owner succeeds even when saved top already exceeds saved bottom.", "negative-owner-claims-after-prior-steal"),
    ("omit-flush-fairness", "weakened_fairness", "Nonempty store buffers have no fairness obligation.", "positive-slot-buffered"),
]

mutants = {
    "schema_version": "1.0",
    "task_id": TASK,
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

parser = argparse.ArgumentParser()
parser.add_argument("--manifests", action="store_true")
args = parser.parse_args()

if args.manifests:
    (HERE / "traces.yaml").write_text(yaml.safe_dump(traces, sort_keys=False), encoding="utf-8")
    (HERE / "mutants.yaml").write_text(yaml.safe_dump(mutants, sort_keys=False), encoding="utf-8")

oracle = (HERE / "oracle" / "Solution.tla").read_text(encoding="utf-8")
mutant_root = ROOT / "curation" / "mutants" / TASK
if mutant_root.exists():
    shutil.rmtree(mutant_root)

replacements = {
    "bottom-without-slot": (
        """/\\ phase[Owner] = "pushBottom"
  /\\ IF storeBuffer[Owner] = <<>>
        THEN memSlots[memBottom % Capacity] = pending
        ELSE /\\ Len(storeBuffer[Owner]) = 1
             /\\ Head(storeBuffer[Owner]) =
                  SlotRecord(memBottom % Capacity, pending)""",
        """/\\ phase[Owner] \in {"pushSlot", "pushBottom"}""",
    ),
    "bottom-requires-pending-slot": (
        """/\\ IF storeBuffer[Owner] = <<>>
        THEN memSlots[memBottom % Capacity] = pending
        ELSE /\\ Len(storeBuffer[Owner]) = 1
             /\\ Head(storeBuffer[Owner]) =
                  SlotRecord(memBottom % Capacity, pending)""",
        """/\\ Len(storeBuffer[Owner]) = 1
  /\\ Head(storeBuffer[Owner]) =
       SlotRecord(memBottom % Capacity, pending)""",
    ),
    "finish-before-publication": (
        """/\\ phase[Owner] = "pushDrain"
  /\\ storeBuffer[Owner] = <<>>""",
        '/\\ phase[Owner] = "pushDrain"',
    ),
    "flush-newest-first": ("w == Head(storeBuffer[p])", "w == storeBuffer[p][Len(storeBuffer[p])]"),
    "pop-fence-nondraining": (
        """/\\ phase[Owner] = "popFence"
  /\\ storeBuffer[Owner] = <<>>""",
        '/\\ phase[Owner] = "popFence"',
    ),
    "pop-read-before-fence": ('/\\ phase[Owner] = "popTop"', '/\\ phase[Owner] \\in {"popFence", "popTop"}'),
    "steal-repeat-top": ('/\\ phase[p] = "stealTop"', '/\\ phase[p] \\in {"stealTop", "stealBottom"}'),
    "steal-item-before-bottom": ('/\\ phase[p] = "stealItem"', '/\\ phase[p] \\in {"stealBottom", "stealItem"}'),
    "steal-without-top-cas": (
        """/\\ memTop = savedTop[p]
         /\\ savedTop[p] < savedBottom[p]""",
        """/\\ TRUE
         /\\ savedTop[p] < savedBottom[p]""",
    ),
    "multipop-advances-top": (
        """THEN /\\ contents' = SubSeq(contents, 1, Len(contents) - 1)
               /\\ result' = At(result, Owner, x)
               /\\ UNCHANGED <<memTop, memBottom>>""",
        """THEN /\\ contents' = SubSeq(contents, 1, Len(contents) - 1)
               /\\ result' = At(result, Owner, x)
               /\\ memTop' = memTop + 1
               /\\ UNCHANGED memBottom""",
    ),
    "owner-double-last": ("ELSE IF t = b", "ELSE IF TRUE"),
    "omit-flush-fairness": ("FlushFairness == \\A p \\in Proc : SF_vars(Flush(p))", "FlushFairness == TRUE"),
}

for identifier, _, _, _ in mutant_specs:
    source, target = replacements[identifier]
    if oracle.count(source) != 1:
        raise RuntimeError(f"{identifier}: replacement matched {oracle.count(source)} times")
    mutated = oracle.replace(source, target)
    if identifier == "flush-newest-first":
        mutated = mutated.replace("Tail(storeBuffer[p])", "SubSeq(storeBuffer[p], 1, Len(storeBuffer[p]) - 1)", 1)
    directory = mutant_root / identifier
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "Solution.tla").write_text(mutated, encoding="utf-8")
    shutil.copy2(HERE / "oracle" / "Solution.cfg", directory / "Solution.cfg")
    shutil.copy2(HERE / "oracle" / "submission.json", directory / "submission.json")

example = ROOT / "examples" / "submissions" / TASK / "oracle"
example.mkdir(parents=True, exist_ok=True)
for filename in ("Solution.tla", "Solution.cfg", "submission.json"):
    shutil.copy2(HERE / "oracle" / filename, example / filename)
