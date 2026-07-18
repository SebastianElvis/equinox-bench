#!/usr/bin/env python3
"""Regenerate the unaudited Chase–Lev trace and mutant manifests.

Run from the repository root:
  uv run python tasks/private/chase-lev-work-stealing-deque/private/generate_evidence.py

`tlabench audit-traces` and `record-mutant-audit` subsequently freeze
machine-result digests. This generator intentionally emits the pre-audit form.
"""

import argparse
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
TASK = "chase-lev-work-stealing-deque"


def step(action, *arguments, post=None):
    return {
        "action": action,
        "arguments": list(arguments),
        "post": post or {},
    }


def push(value="a0"):
    return [
        step("BeginPush", value),
        step("WriteBottom"),
        step("PublishBottom"),
    ]


def pop():
    return [step("BeginPop"), step("ReadPop"), step("ClaimPop"), step("FinishPop")]


def steal(p="thief0"):
    return [
        step("BeginSteal", p),
        step("ReadStealTop", p),
        step("ReadStealBottom", p),
        step("ReadStealItem", p),
        step("ClaimSteal", p),
        step("FinishSteal", p),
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


positive = [
    witness("positive-begin-push", "positive", "Owner reserves a push value.", [step("BeginPush", "a0", post={"pending": "a0"})]),
    witness("positive-write-before-publish", "positive", "Slot write is visible before logical publication.", [step("BeginPush", "a0"), step("WriteBottom", post={"bottom": "0", "contents": "<<>>"})]),
    witness("positive-publish", "positive", "Publishing bottom appends the pending item.", push()[:-1] + [step("PublishBottom", post={"bottom": "1", "contents": "<<a0>>", "pushes": "1"})]),
    witness("positive-concurrent-two-success", "positive", "A thief removes the old item while the owner retains its previously classified multi-item pop.", push("a0") + [step("Grow")] + push("b0") + [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0"), step("BeginPop"), step("ReadPop"), step("ReadStealItem", "thief0"), step("ClaimSteal", "thief0", post={"contents": "<<b0>>", "top": "1", "bottom": "1", "result": "[result EXCEPT ![thief0] = a0]"}), step("ClaimPop", post={"contents": "<<>>", "top": "1", "bottom": "1", "result": "[result EXCEPT ![Owner] = b0]"})], config="medium"),
    witness("positive-empty-pop", "positive", "Owner observes and completes an empty pop.", [step("BeginPop"), step("ReadPop", post={"result": "[result EXCEPT ![Owner] = Empty]"}), step("FinishPop", post={"pops": "1"})]),
    witness("positive-owner-last-win", "positive", "Owner claims the only item through top.", push() + [step("BeginPop"), step("ReadPop"), step("ClaimPop", post={"top": "1", "bottom": "1", "contents": "<<>>", "result": "[result EXCEPT ![Owner] = a0]"})]),
    witness("positive-owner-last-finish", "positive", "Successful last-item pop completes.", push() + pop()[:-1] + [step("FinishPop", post={"pops": "1"})]),
    witness("positive-empty-steal", "positive", "A thief snapshots an empty deque and completes.", [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0", post={"result": "[result EXCEPT ![thief0] = Empty]"}), step("FinishSteal", "thief0")]),
    witness("positive-steal-read", "positive", "A thief reads the top circular slot.", push() + steal()[:4]),
    witness("positive-steal-success", "positive", "A thief CAS-claims the oldest item.", push() + steal()[:-1], config="small"),
    witness("positive-steal-finish", "positive", "A successful steal completes and counts.", push() + steal()[:-1] + [step("FinishSteal", "thief0", post={"steals": "1"})]),
    witness("positive-thief-wins-last", "positive", "Thief wins after owner decrements bottom on the last item.", push() + [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0"), step("BeginPop"), step("ReadPop"), step("ReadStealItem", "thief0"), step("ClaimSteal", "thief0", post={"top": "1", "bottom": "0", "contents": "<<>>"})]),
    witness("positive-owner-loses-last", "positive", "Owner normalizes bottom after thief wins the final item.", push() + [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0"), step("BeginPop"), step("ReadPop"), step("ReadStealItem", "thief0"), step("ClaimSteal", "thief0"), step("ClaimPop", post={"top": "1", "bottom": "1", "result": "[result EXCEPT ![Owner] = Empty]"})]),
    witness("positive-multi-pop", "positive", "Owner pops newest while an older item remains.", push() + [step("Grow")] + push() + [step("BeginPop"), step("ReadPop"), step("ClaimPop", post={"contents": "<<a0>>", "top": "0", "bottom": "1"})], config="medium"),
    witness("positive-circular-reuse", "positive", "Monotone index one reuses the next circular cell.", push() + pop() + push()[:-1] + [step("PublishBottom", post={"top": "1", "bottom": "2", "contents": "<<a0>>"})], config="medium"),
    witness("positive-wrapped-growth", "positive", "Growth copies a live item whose logical top has crossed capacity.", push() + pop() + push() + pop() + push() + [step("Grow", post={"growthTop": "2", "capacity": "4", "contents": "<<a0>>", "slots": "[slots EXCEPT ![2] = a0]"})], config="medium"),
    witness("positive-two-thieves-active", "positive", "Two thieves can reserve concurrent attempts.", push("red0") + [step("BeginSteal", "z9"), step("BeginSteal", "m7", post={"phase": "[phase EXCEPT ![z9] = \"stealTop\", ![m7] = \"stealTop\"]"})], config="edge"),
    witness("positive-stale-thief-loses", "positive", "Second thief loses after the first advances top.", push("red0") + [step("BeginSteal", "z9"), step("BeginSteal", "m7"), step("ReadStealTop", "z9"), step("ReadStealTop", "m7"), step("ReadStealBottom", "z9"), step("ReadStealBottom", "m7"), step("ReadStealItem", "z9"), step("ReadStealItem", "m7"), step("ClaimSteal", "z9"), step("ClaimSteal", "m7", post={"result": "[result EXCEPT ![m7] = Empty]"})], config="edge"),
    witness("positive-grow-retains-stale-cell", "positive", "Growth does not clear an unrelated stale physical cell.", push() + pop() + push() + [step("Grow", post={"slots": "slots"})], config="medium"),
    witness("positive-sticky-observation", "positive", "Finishing a steal retains saved observations.", push() + steal()[:-1] + [step("FinishSteal", "thief0", post={"savedTop": "[p \\in Proc |-> 0]", "savedItem": "[savedItem EXCEPT ![thief0] = a0]"})]),
]

negative = [
    witness("negative-write-without-begin", "negative", "Owner cannot write without BeginPush.", [step("WriteBottom")]),
    witness("negative-publish-without-write", "negative", "Owner cannot publish from idle.", [step("PublishBottom")]),
    witness("negative-grow-empty", "negative", "Empty deque cannot grow.", [step("Grow")]),
    witness("negative-second-push-when-full", "negative", "Reserve-slot full condition blocks a second push before growth.", push() + [step("BeginPush", "a0")]),
    witness("negative-owner-steals", "negative", "Distinguished owner cannot begin a steal.", [step("BeginSteal", "owner0")]),
    witness("negative-thief-read-without-begin", "negative", "Thief cannot read top from idle.", [step("ReadStealTop", "thief0")]),
    witness("negative-thief-bottom-before-top", "negative", "Thief cannot snapshot bottom before top.", [step("BeginSteal", "thief0"), step("ReadStealBottom", "thief0")]),
    witness("negative-thief-item-before-bottom", "negative", "Thief cannot read a slot before its nonempty bottom snapshot.", [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealItem", "thief0")]),
    witness("negative-claim-without-item-read", "negative", "Thief cannot claim before reading the item.", push() + [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0"), step("ClaimSteal", "thief0")]),
    witness("negative-finish-active-steal", "negative", "Thief cannot finish before reaching stealFinish.", [step("BeginSteal", "thief0"), step("FinishSteal", "thief0")]),
    witness("negative-double-last-item", "negative", "Owner cannot also obtain the final item after thief wins.", push() + [step("BeginSteal", "thief0"), step("ReadStealTop", "thief0"), step("ReadStealBottom", "thief0"), step("BeginPop"), step("ReadPop"), step("ReadStealItem", "thief0"), step("ClaimSteal", "thief0"), step("ClaimPop", post={"result": "[result EXCEPT ![Owner] = a0]"})]),
    witness("negative-stale-thief-succeeds", "negative", "Second thief cannot succeed with stale saved top.", push("red0") + [step("BeginSteal", "z9"), step("BeginSteal", "m7"), step("ReadStealTop", "z9"), step("ReadStealTop", "m7"), step("ReadStealBottom", "z9"), step("ReadStealBottom", "m7"), step("ReadStealItem", "z9"), step("ReadStealItem", "m7"), step("ClaimSteal", "z9"), step("ClaimSteal", "m7", post={"result": "[result EXCEPT ![m7] = red0]"})], config="edge"),
    witness("negative-readpop-no-decrement", "negative", "Nonempty ReadPop must decrement bottom.", push() + [step("BeginPop"), step("ReadPop", post={"bottom": "1"})]),
    witness("negative-write-publishes", "negative", "WriteBottom cannot append logical contents.", [step("BeginPush", "a0"), step("WriteBottom", post={"contents": "<<a0>>"})]),
    witness("negative-publish-wrong-slot", "negative", "Publication cannot change the already written circular slot.", [step("BeginPush", "a0"), step("WriteBottom"), step("PublishBottom", post={"slots": "[i \\in 0..3 |-> None]"})]),
    witness("negative-steal-success-no-top", "negative", "Successful thief claim must advance top.", push() + steal()[:4] + [step("ClaimSteal", "thief0", post={"top": "0", "result": "[result EXCEPT ![thief0] = a0]"})]),
    witness("negative-owner-multipop-advances-top", "negative", "Multi-item owner pop must not advance top.", push() + [step("Grow")] + push() + [step("BeginPop"), step("ReadPop"), step("ClaimPop", post={"top": "1"})], config="medium"),
    witness("negative-grow-renumbers-top", "negative", "Growth preserves logical top.", push() + [step("Grow", post={"top": "1"})]),
    witness("negative-grow-clears-live", "negative", "Growth must copy the live item.", push() + [step("Grow", post={"contents": "<<>>"})]),
    witness("negative-beyond-steal-reservations", "negative", "At most MaxOps steal attempts can begin.", [step("BeginSteal", "z9"), step("BeginSteal", "m7"), step("FinishSteal", "z9"), step("BeginSteal", "z9")], config="edge"),
]

traces = {"schema_version": "1.0", "task_id": TASK, "witnesses": positive + negative}

mutant_specs = [
    ("publish-before-write", "reordered_memory_operation", "WriteBottom also publishes bottom.", "negative-write-publishes"),
    ("steal-current-bottom", "stale_epoch", "ClaimSteal checks current bottom instead of saved bottom.", "positive-thief-wins-last"),
    ("steal-without-top-cas", "dropped_guard", "ClaimSteal ignores saved-top equality.", "negative-stale-thief-succeeds"),
    ("multipop-advances-top", "split_atomic_action", "Multi-item owner pop increments top.", "negative-owner-multipop-advances-top"),
    ("current-top-reclassification", "stale_epoch", "Owner reclassifies a saved multi-item pop using current top.", "positive-concurrent-two-success"),
    ("grow-without-copy", "stale_epoch", "Growth changes capacity without copying wrapped live cells.", "positive-wrapped-growth"),
    ("grow-clears-stale", "stale_epoch", "Growth clears every non-live physical cell.", "positive-grow-retains-stale-cell"),
    ("physical-counter-wrap", "stale_epoch", "Logical top wraps with capacity.", "positive-circular-reuse"),
    ("steal-item-before-bottom", "reordered_memory_operation", "Thief reads a slot before establishing a nonempty snapshot.", "negative-thief-item-before-bottom"),
    ("no-steal-reservation", "dropped_guard", "Concurrent begins can overflow completed steal bound.", "negative-beyond-steal-reservations"),
    ("clear-saved-on-finish", "stale_epoch", "FinishSteal clears sticky saved observations.", "positive-sticky-observation"),
    ("omit-thief-claim-fairness", "weakened_fairness", "ClaimSteal has no weak-fairness obligation.", "positive-steal-read"),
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
parser.add_argument(
    "--manifests",
    action="store_true",
    help="overwrite traces.yaml and mutants.yaml with unaudited manifests",
)
args = parser.parse_args()

if args.manifests:
    (ROOT / "traces.yaml").write_text(
        yaml.safe_dump(traces, sort_keys=False), encoding="utf-8"
    )
    (ROOT / "mutants.yaml").write_text(
        yaml.safe_dump(mutants, sort_keys=False), encoding="utf-8"
    )

oracle = (ROOT / "oracle" / "Solution.tla").read_text(encoding="utf-8")
mutant_root = ROOT.parents[3] / "curation" / "mutants" / TASK

replacements = {
    "publish-before-write": (
        '/\\ phase\' = At(phase, Owner, "pushPublish")',
        '/\\ phase\' = At(phase, Owner, "pushPublish")\n'
        "  /\\ bottom' = bottom + 1\n"
        "  /\\ contents' = Append(contents, pending)",
    ),
    "steal-current-bottom": (
        "/\\ savedTop[p] < savedBottom[p]",
        "/\\ savedTop[p] < bottom",
    ),
    "steal-without-top-cas": (
        "/\\ savedTop[p] = top\n         /\\ savedTop[p] < savedBottom[p]",
        "/\\ TRUE\n         /\\ savedTop[p] < savedBottom[p]",
    ),
    "multipop-advances-top": (
        '/\\ phase\' = At(phase, Owner, "popFinish")\n'
        "               /\\ UNCHANGED <<top, bottom>>",
        '/\\ phase\' = At(phase, Owner, "popFinish")\n'
        "               /\\ top' = top + 1\n"
        "               /\\ UNCHANGED bottom",
    ),
    "current-top-reclassification": (
        "IN IF savedTop[Owner] < b",
        "IN IF t < b",
    ),
    "grow-without-copy": (
        "/\\ slots' =\n"
        "       [i \\in Indices |->\n"
        "          IF \\E j \\in LiveIndices : i = j % MaxCapacity\n"
        "          THEN LET j == CHOOSE k \\in LiveIndices : i = k % MaxCapacity\n"
        "               IN slots[j % capacity]\n"
        "          ELSE slots[i]]",
        "/\\ slots' = slots",
    ),
    "grow-clears-stale": (
        "          ELSE slots[i]]",
        "          ELSE None]",
    ),
    "physical-counter-wrap": (
        "/\\ top' = top + 1\n"
        "                   /\\ bottom' = top + 1",
        "/\\ top' = (top + 1) % capacity\n"
        "                   /\\ bottom' = (top + 1) % capacity",
    ),
    "steal-item-before-bottom": (
        '/\\ phase[p] = "stealItem"',
        '/\\ phase[p] \\in {"stealBottom", "stealItem"}',
    ),
    "no-steal-reservation": (
        "/\\ begunSteals < MaxOps",
        "/\\ steals < MaxOps",
    ),
    "clear-saved-on-finish": (
        "/\\ steals' = steals + 1\n"
        "  /\\ UNCHANGED <<top, bottom, capacity, slots, contents, pending, result,\n"
        "                 savedTop, savedBottom, savedItem, pushes, pops, grown>>",
        "/\\ steals' = steals + 1\n"
        "  /\\ savedTop' = At(savedTop, p, 0)\n"
        "  /\\ savedItem' = At(savedItem, p, None)\n"
        "  /\\ UNCHANGED <<top, bottom, capacity, slots, contents, pending, result,\n"
        "                 savedBottom, pushes, pops, grown>>",
    ),
    "omit-thief-claim-fairness": (
        "       /\\ WF_vars(ClaimSteal(p))\n",
        "",
    ),
}

for identifier, _, _, _ in mutant_specs:
    source, target = replacements[identifier]
    count = oracle.count(source)
    if count != 1:
        raise RuntimeError(f"{identifier}: replacement matched {count} times")
    directory = mutant_root / identifier
    directory.mkdir(parents=True, exist_ok=True)
    mutated = oracle.replace(source, target)
    if identifier == "publish-before-write":
        mutated = mutated.replace(
            "/\\ UNCHANGED <<top, bottom, capacity, contents, pending, result,",
            "/\\ UNCHANGED <<top, capacity, pending, result,",
            1,
        )
    (directory / "Solution.tla").write_text(mutated, encoding="utf-8")
    shutil.copy2(ROOT / "oracle" / "Solution.cfg", directory / "Solution.cfg")
    shutil.copy2(
        ROOT / "oracle" / "submission.json", directory / "submission.json"
    )
