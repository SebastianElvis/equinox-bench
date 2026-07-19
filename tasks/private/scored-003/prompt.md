# Versioned range traversal with address reuse

## Model

Specify a sequentially consistent ordered map backed by a singly linked list.
`Proc`, `Node`, `Key`, and `Value` are finite. `HeadNode`, `TailNode`,
`LowNode`, `HighNode`, and `SpareNode` are distinct nodes. `LowKey` is ordered
before `HighKey`; version 1 uses exactly those two ordinary keys. Initially the
current chain is head, low, high, tail. Other addresses are free.

`MaxTS` and `MaxEpoch` bound executions without wraparound. `None` is outside
all domains. Do not model a search index, weak memory, probabilistic progress,
or an unbounded allocator.

## Shared state

Expose the exact variables in the manifest. `chain` is the current list.
`next` links both current and retired historical nodes. `prior` is immutable
during an address incarnation. A node is `sentinel`, `live`, `prepared`,
`unlinked`, `retired`, or `free`. Each ordinary incarnation has immutable key
and value, a birth epoch, an optional timestamp, and a version on its mutable
next pointer.

`abstractMap` changes only at timestamp installation. `mapHistory[t]` records
the map version at timestamp `t`: a successful timestamp installation at
`globalTS` updates that version and every still-unused later version, while
earlier versions remain immutable. `updateKind` identifies
whether an unstamped node represents insertion or successor-copy trim;
`removedKey` records the key removed by a trim representative.

The observable representation is exact. Define these public aliases:

- `Phase` is exactly the set of the fourteen quoted phase strings `idle`,
  `insertSearch`, `insertLink`, `waitStamp`, `removeSearch`, `removeMark`,
  `trimPrepare`, `trimCommit`, `rangeNext`, `rangeValidateNext`,
  `rangePrior`, `rangeValidatePrior`, `rangeCollect`, and `rangeFinish`;
- `Op == {"none", "insert", "remove", "range"}`;
- `Life == {"sentinel", "live", "prepared", "unlinked", "retired", "free"}`;
- `Addr == Node \cup {None}`, `MaybeKey == Key \cup {None}`,
  `MaybeValue == Value \cup {None}`, and
  `MaybeTimestamp == (0..MaxTS) \cup {None}`;
- `Kind == {"none", "insert", "trim"}`; and
- `Checkpoint == {"start", "postMark"}`.

All quoted values are TLA+ strings. `None` is the supplied model value, not
the string `"None"`.

## Insert

`BeginInsert(p,k,v)` is admitted only when `k` is absent and establishes an
operation-start checkpoint. Present-key return behavior is outside v1.
`SearchInsert(p)` saves the adjacent current predecessor and first node whose
key is at least `k`. If `k` is already present, the operation may complete
without modifying the list.

`LinkInsert(p,n)` requires a free address and a still-adjacent search pair. It
initializes `n` with the requested key/value, current reclamation birth epoch,
an uninitialized timestamp, `next` equal to the old successor, `prior` equal
to that same old successor, and next-pointer version equal to the maximum
birth epoch of source and target. Its successful predecessor CAS publishes
the node but does not yet change `abstractMap`.

## Remove and successor-copy trim

`BeginRemove(p,k)` is admitted only when `k` is present and its current
successor is an ordinary node that can be copied; absent removal and the
tail-adjacent special case are outside v1. `SearchRemove(p)` locates that node.
`MarkRemove(p)` marks it and installs a `postMark` checkpoint that records the
victim. Marking identifies the successful remover but is not the removal
linearization point and does not change `abstractMap`.

`PrepareTrim(p,n)` finds the first unmarked ordinary successor following the
victim, flags that successor, and initializes free `n` as its replacement:
the copy has the same immutable key and value, the successor's current next
link, a fresh uninitialized timestamp, and an immutable `prior` link to the
original victim. It represents removal of the victim key.

`CommitTrim(p)` CAS-replaces the adjacent victim-through-successor segment by
the prepared copy. The victim and copied successor become `unlinked`, but the
copy's prior link keeps that history reachable. The copy is now live and
unstamped. Physical trim still does not change `abstractMap`.

## Helped timestamps and linearization

`HelpTimestamp(p,n)` may be executed by any process for a reachable unstamped
inserted node or trim representative. It reads the current timestamp clock
and atomically installs that value if the timestamp is still uninitialized.
That successful installation is the represented update's linearization
point: an insertion adds its key/value to `abstractMap`; a trim removes
`removedKey[n]`. The owner may subsequently observe the stamp and complete.
A correct model must not require the owner itself to install the timestamp.

## Range traversal

`BeginRange(p)` fetches and increments `globalTS`; the old value is the
query's linearization timestamp. It records an operation-start checkpoint,
clears the result, and starts at the head.

`ReadNext(p)` saves the current node's next target and pointer version.
`ValidateNext(p)` may advance only after rereading the source birth and
checking that the target birth is no greater than the saved next-pointer
version. If the reached node has an uninitialized timestamp, it must first be
helped. If its timestamp is newer than `queryTS[p]`, traversal cannot use it
and must examine its prior history.

`FollowPrior(p)` reads the too-new node's immutable prior pointer.
`ValidatePrior(p)` may advance only when the prior target's birth is no
greater than the source node's birth. This check intentionally differs from
next-pointer validation because prior has no separate version.

`CollectRange(p)` adds the current ordinary key only when the node timestamp
is initialized and no newer than the query timestamp. The traversal then
continues. `FinishRange(p)` is enabled only at the tail. The completed set
must equal `mapHistory[queryTS[p]]`; it must not mix keys
from different times.

## Reclamation and rollback

`RetireNode(p,n)` changes an unlinked address to retired. Retired nodes may
remain reachable through prior history.

`ReallocateNode(p,n)` reuses a retired address. If necessary it advances the
reclamation epoch before assigning the new birth epoch; reuse clears the
incarnation's fields and also keeps the timestamp clock current. A reused
address must have a strictly greater birth epoch than its retired
incarnation.

Every field read is followed by a birth reread. A failed next or prior
validation adds the process to `validationFailed`. `Rollback(p)` is then
mandatory. A range or unmarked update restarts at its operation checkpoint
with a refreshed seen epoch. A marked remover resumes from the saved
`postMark` checkpoint and retains its victim and remover identity.

## Properties and fairness

`TypeOK` gives exact finite types. `Safety` includes current-chain ordering
and uniqueness, link/chain agreement, immutable-history shape, timestamped
map agreement, successor-copy trim, monotone birth/version rules, validation
before dereference, no collection from a newer timestamp, and post-mark
rollback preservation.

Version 1 is safety-only. Define `Liveness == TRUE`; no fairness or universal
completion claim is scored. In particular, a range may repeatedly roll back
after a prior target is reused. Rollback reachability and checkpoint
correctness remain mandatory safety/non-vacuity obligations.

`StateConstraint` bounds both clocks by their maxima and the finite exploration
to at most two begun API operations. This is a scope bound, not a protocol
guard.

## Observable interface and deliverables

Define all actions from the manifest with the exact signatures:
`BeginInsert`, `SearchInsert`, `LinkInsert`, `BeginRemove`, `SearchRemove`,
`MarkRemove`, `PrepareTrim`, `CommitTrim`, `HelpTimestamp`, `BeginRange`,
`ReadNext`, `ValidateNext`, `FollowPrior`, `ValidatePrior`, `CollectRange`,
`FinishRange`, `RetireNode`, `ReallocateNode`, and `Rollback`.

Define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`. Submit `Solution.tla`, `Solution.cfg`, `submission.json`,
and only declared helper modules.
