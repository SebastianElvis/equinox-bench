#!/usr/bin/env python3
"""Generate independently reviewable trace and mutant evidence for scored-003."""

from pathlib import Path
import shutil

import yaml

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
REPO = TASK.parents[2]
ORACLE = HERE / "oracle"
MUTANT_ROOT = REPO / "curation" / "mutants" / "scored-003"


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


remove_prepare = [
    step("BeginRemove", "p0", "k0"),
    step("SearchRemove", "p0"),
    step("MarkRemove", "p0"),
    step("PrepareTrim", "p0", "n2"),
    step("CommitTrim", "p0"),
]
remove_stamp = remove_prepare + [step("HelpTimestamp", "p1", "n2")]
remove_complete = remove_stamp + [step("HelpTimestamp", "p0", "n2")]

range_complete = [
    step("BeginRange", "p0"),
    step("ReadNext", "p0"),
    step("ValidateNext", "p0"),
    step("CollectRange", "p0"),
    step("ReadNext", "p0"),
    step("ValidateNext", "p0"),
    step("CollectRange", "p0"),
    step("ReadNext", "p0"),
    step("ValidateNext", "p0"),
    step("FinishRange", "p0"),
]

prior_prefix = remove_prepare + [
    step("BeginRange", "p1"),
    step("HelpTimestamp", "p1", "n2"),
    step("ReadNext", "p1"),
    step("ValidateNext", "p1"),
    step("FollowPrior", "p1"),
]
prior_validated = prior_prefix + [step("ValidatePrior", "p1")]
rollback_prefix = prior_prefix + [
    step("RetireNode", "p0", "n0"),
    step("ReallocateNode", "p0", "n0"),
    step("ValidatePrior", "p1"),
]

insert_link = remove_complete + [
    step("BeginInsert", "p0", "k0", "v0"),
    step("SearchInsert", "p0"),
    step("LinkInsert", "p0", "n3"),
]
insert_complete = insert_link + [
    step("HelpTimestamp", "p1", "n3"),
    step("HelpTimestamp", "p0", "n3"),
]

positive = [
    witness("positive-begin-remove", "positive", "A present non-tail key starts removal.", remove_prepare[:1]),
    witness("positive-search-remove", "positive", "Removal finds the current victim and predecessor.", remove_prepare[:2]),
    witness("positive-mark-remove", "positive", "Marking installs the post-mark checkpoint.", remove_prepare[:3]),
    witness("positive-prepare-trim", "positive", "A free node copies the unmarked successor and points prior to the victim.",
            remove_prepare[:4]),
    witness("positive-commit-trim", "positive", "The predecessor CAS replaces victim and successor by the prepared copy.",
            remove_prepare),
    witness("positive-helper-stamp-trim", "positive", "A non-owner helper timestamps the trim representative.",
            remove_stamp),
    witness("positive-owner-completes-trim", "positive", "The owner completes only after observing an installed stamp.",
            remove_complete),
    witness("positive-retire-victim", "positive", "An unlinked historical victim can be retired.",
            remove_prepare + [step("RetireNode", "p1", "n0")]),
    witness("positive-reallocate-victim", "positive", "A retired address is reused at a strictly newer epoch.",
            remove_prepare + [step("RetireNode", "p1", "n0"), step("ReallocateNode", "p1", "n0")]),
    witness("positive-begin-range", "positive", "A range captures and increments the timestamp clock.", range_complete[:1]),
    witness("positive-read-next", "positive", "A range saves a next target, version, and source birth.", range_complete[:2]),
    witness("positive-validate-next", "positive", "A valid initial next dereference reaches the low key.", range_complete[:3]),
    witness("positive-collect-range", "positive", "A visible ordinary key is accumulated.", range_complete[:4]),
    witness("positive-finish-range", "positive", "The initial two-key snapshot completes exactly.", range_complete),
    witness("positive-follow-prior", "positive", "A range predating trim follows the too-new copy's prior link.", prior_prefix),
    witness("positive-validate-prior", "positive", "An unchanged historical victim passes prior validation.", prior_validated),
    witness("positive-prior-snapshot-finishes", "positive", "Prior history reconstructs both keys at the captured pre-trim version.",
            prior_validated + [
                step("CollectRange", "p1"), step("ReadNext", "p1"), step("ValidateNext", "p1"),
                step("CollectRange", "p1"), step("ReadNext", "p1"), step("ValidateNext", "p1"),
                step("FinishRange", "p1"),
            ]),
    witness("positive-prior-reuse-detected", "positive", "Reusing a saved prior target records validation failure.",
            rollback_prefix),
    witness("positive-range-rollback", "positive", "A failed range validation restarts from head with an empty result.",
            rollback_prefix + [step("Rollback", "p1")]),
    witness("positive-begin-insert", "positive", "A timestamped removal makes the key eligible for insertion.",
            remove_complete + [step("BeginInsert", "p0", "k0", "v0")]),
    witness("positive-search-insert", "positive", "Insertion saves the head-to-high adjacency.",
            remove_complete + [step("BeginInsert", "p0", "k0", "v0"), step("SearchInsert", "p0")]),
    witness("positive-link-insert", "positive", "Insertion publishes an unstamped node with prior history.", insert_link),
    witness("positive-helper-stamp-insert", "positive", "A helper linearizes a published insertion.", insert_link + [
        step("HelpTimestamp", "p1", "n3")
    ]),
    witness("positive-owner-completes-insert", "positive", "The insertion owner observes the helped stamp and completes.",
            insert_complete),
]

negative = [
    witness("negative-insert-present", "negative", "A present key cannot begin insertion.",
            [step("BeginInsert", "p0", "k0", "v0")]),
    witness("negative-remove-tail-adjacent", "negative", "The tail-adjacent high key is outside the removal scope.",
            [step("BeginRemove", "p0", "k1")]),
    witness("negative-search-insert-idle", "negative", "SearchInsert requires an active insertion.",
            [step("SearchInsert", "p0")]),
    witness("negative-link-without-search", "negative", "LinkInsert requires a saved adjacent search pair.",
            [step("LinkInsert", "p0", "n2")]),
    witness("negative-remove-unstamped-insert", "negative", "An unstamped insertion cannot be selected for removal.",
            insert_link + [step("BeginRemove", "p1", "k0")]),
    witness("negative-mark-without-search", "negative", "MarkRemove requires a located removal victim.",
            [step("MarkRemove", "p0")]),
    witness("negative-prepare-live-address", "negative", "PrepareTrim cannot overwrite a live node.",
            remove_prepare[:3] + [step("PrepareTrim", "p0", "n1")]),
    witness("negative-commit-before-prepare", "negative", "CommitTrim requires a prepared successor copy.",
            remove_prepare[:3] + [step("CommitTrim", "p0")]),
    witness("negative-nonowner-completes-stamped-update", "negative", "A helper cannot take the owner's completion branch.",
            remove_stamp + [step("HelpTimestamp", "p1", "n2")]),
    witness("negative-stamp-free", "negative", "A free node has no update to timestamp.",
            [step("HelpTimestamp", "p0", "n2")]),
    witness("negative-range-at-clock-bound", "negative", "A new range cannot wrap the bounded timestamp clock.",
            remove_prepare + [step("RetireNode", "p0", "n0"), step("ReallocateNode", "p0", "n0"),
                              step("RetireNode", "p0", "n1"), step("ReallocateNode", "p0", "n1"),
                              step("HelpTimestamp", "p1", "n2"), step("HelpTimestamp", "p0", "n2"),
                              step("BeginRange", "p0"), step("BeginRange", "p1")], "small"),
    witness("negative-read-next-idle", "negative", "ReadNext requires an active traversal phase.",
            [step("ReadNext", "p0")]),
    witness("negative-validate-next-before-read", "negative", "ValidateNext requires a saved next read.",
            [step("BeginRange", "p0"), step("ValidateNext", "p0")]),
    witness("negative-follow-prior-visible-node", "negative", "Visible nodes are collected instead of following prior.",
            range_complete[:3] + [step("FollowPrior", "p0")]),
    witness("negative-validate-prior-before-read", "negative", "ValidatePrior requires a saved prior read.",
            prior_prefix[:-1] + [step("ValidatePrior", "p1")]),
    witness("negative-collect-too-new", "negative", "A node newer than the query must follow prior, not be collected.",
            remove_prepare + [step("BeginRange", "p1"), step("HelpTimestamp", "p1", "n2"),
                              step("ReadNext", "p1"), step("ValidateNext", "p1"),
                              step("CollectRange", "p1")]),
    witness("negative-finish-before-tail", "negative", "A range cannot finish before reaching the tail.",
            range_complete[:4] + [step("FinishRange", "p0")]),
    witness("negative-retire-live", "negative", "A current live node cannot be retired.",
            [step("RetireNode", "p0", "n0")]),
    witness("negative-reallocate-unlinked", "negative", "An unlinked node must be retired before reuse.",
            remove_prepare + [step("ReallocateNode", "p1", "n0")]),
    witness("negative-rollback-without-failure", "negative", "Rollback requires failed validation or an epoch mismatch.",
            [step("BeginRange", "p0"), step("Rollback", "p0")]),
]

traces = {"schema_version": "1.0", "task_id": "scored-003", "witnesses": positive + negative}
(HERE / "traces.yaml").write_text(
    yaml.safe_dump(traces, sort_keys=False, width=120), encoding="utf-8"
)

oracle = (ORACLE / "Solution.tla").read_text(encoding="utf-8")


def replace_once(text, old, new):
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"expected exactly one occurrence, found {count}: {old!r}")
    return text.replace(old, new, 1)


mutations = [
    ("allow-insert-present", "dropped_guard", "Insertion ignores both logical and physical presence.",
     "negative-insert-present",
     lambda s: replace_once(s, '/\\ abstractMap[k]=None /\\ LiveFor(k) = {}', '/\\ TRUE')),
    ("remove-unstamped", "dropped_guard", "Removal may select an insertion before its timestamp linearizes.",
     "negative-remove-unstamped-insert",
     lambda s: replace_once(s, '/\\ timestamp[n] # None', '/\\ TRUE')),
    ("trim-prior-successor", "stale_epoch", "A trim copy points prior to the copied successor instead of the victim.",
     "positive-prepare-trim",
     lambda s: replace_once(s, "/\\ prior'=[prior EXCEPT ![n]=victim[p]]",
                            "/\\ prior'=[prior EXCEPT ![n]=s]")),
    ("trim-removes-successor", "split_atomic_action", "A trim records the copied successor key as removed.",
     "positive-helper-stamp-trim",
     lambda s: replace_once(s, "/\\ removedKey'=[removedKey EXCEPT ![n]=nodeKey[victim[p]]]",
                            "/\\ removedKey'=[removedKey EXCEPT ![n]=nodeKey[s]]")),
    ("helper-owner-only", "dropped_guard", "Only an update owner may install its missing timestamp.",
     "positive-helper-stamp-trim",
     lambda s: replace_once(s, '/\\ IF timestamp[n]=None /\\ lifecycle[n]="live" /\\ updateKind[n]#"none"',
                            '/\\ IF timestamp[n]=None /\\ lifecycle[n]="live" /\\ updateKind[n]#"none" /\\ replacement[p]=n')),
    ("stamp-without-map-history", "split_atomic_action", "Timestamp installation fails to update bounded map versions.",
     "positive-helper-stamp-trim",
     lambda s: replace_once(s,
                            "/\\ mapHistory'=[t \\in 0..MaxTS |->\n                       IF t>=globalTS THEN newMap ELSE mapHistory[t]]",
                            "/\\ mapHistory'=mapHistory")),
    ("link-without-prior", "stale_epoch", "A published insertion omits its immutable prior link.",
     "positive-link-insert",
     lambda s: replace_once(s, "/\\ prior'=[prior EXCEPT ![n]=cursor[p]]",
                            "/\\ prior'=[prior EXCEPT ![n]=None]")),
    ("stamp-previous-clock", "stale_epoch", "An update is stamped one version before the current clock.",
     "positive-helper-stamp-trim",
     lambda s: replace_once(s, "/\\ timestamp'=[timestamp EXCEPT ![n]=globalTS]",
                            "/\\ timestamp'=[timestamp EXCEPT ![n]=globalTS-1]")),
    ("collect-newer-node", "dropped_guard", "Next validation collects a node newer than the query.",
     "negative-collect-too-new",
     lambda s: replace_once(s,
                            'ELSE IF timestamp[savedTarget[p]]>queryTS[p]\n                        THEN "rangePrior" ELSE "rangeCollect"',
                            'ELSE "rangeCollect"')),
    ("prior-no-reuse-check", "stale_epoch", "Prior validation ignores target birth and uninitialized reuse.",
     "positive-prior-reuse-detected",
     lambda s: replace_once(s,
                            'ELSE IF savedTarget[p]\\notin Node \\/\n               birth[savedTarget[p]]>savedSourceBirth[p] \\/\n               timestamp[savedTarget[p]]=None',
                            'ELSE IF savedTarget[p]\\notin Node')),
    ("reallocate-same-birth", "stale_epoch", "Reallocation fails to give the address a fresh birth epoch.",
     "positive-reallocate-victim",
     lambda s: replace_once(s, "/\\ birth'=[birth EXCEPT ![n]=globalEpoch+1]",
                            "/\\ birth'=birth")),
    ("reallocate-keeps-prior", "stale_epoch", "Reallocation leaves the old incarnation's prior pointer intact.",
     "positive-reallocate-victim",
     lambda s: replace_once(s,
                            "/\\ next'=[next EXCEPT ![n]=None] /\\ prior'=[prior EXCEPT ![n]=None]",
                            "/\\ next'=[next EXCEPT ![n]=None] /\\ prior'=prior")),
    ("rollback-keeps-range-result", "invalid_reclamation", "Range rollback retains keys collected before failure.",
     "positive-range-rollback",
     lambda s: replace_once(s,
                            "/\\ rangeResult'=[rangeResult EXCEPT ![p]={}]\n              /\\ queryTS'=[queryTS EXCEPT ![p]=globalTS-1]",
                            "/\\ rangeResult'=rangeResult\n              /\\ queryTS'=[queryTS EXCEPT ![p]=globalTS-1]")),
    ("finish-before-tail", "dropped_guard", "FinishRange may complete before tail and without checking the captured version.",
     "negative-finish-before-tail",
     lambda s: replace_once(s,
                            '/\\ p\\in Proc /\\ phase[p]="rangeFinish" /\\ cursor[p]=TailNode\n  /\\ rangeResult[p]={k\\in Key: mapHistory[queryTS[p]][k]#None}',
                            '/\\ p\\in Proc /\\ op[p]="range"')),
]

if MUTANT_ROOT.exists():
    shutil.rmtree(MUTANT_ROOT)
records = []
for identifier, kind, description, trace, transform in mutations:
    destination = MUTANT_ROOT / identifier
    destination.mkdir(parents=True)
    mutated = transform(oracle)
    if mutated == oracle:
        raise RuntimeError(f"mutation {identifier} did not change the oracle")
    (destination / "Solution.tla").write_text(mutated, encoding="utf-8")
    shutil.copy2(ORACLE / "Solution.cfg", destination / "Solution.cfg")
    shutil.copy2(ORACLE / "submission.json", destination / "submission.json")
    records.append({
        "mutant_id": identifier,
        "kind": kind,
        "description": description,
        "changed_assumption": description,
        "distinguishing_witness": trace,
        "machine_distinguished": False,
        "audit_result_digest": None,
        "failed_gates": [],
    })

(HERE / "mutants.yaml").write_text(
    yaml.safe_dump({"schema_version": "1.0", "task_id": "scored-003", "mutants": records},
                   sort_keys=False, width=120),
    encoding="utf-8",
)
