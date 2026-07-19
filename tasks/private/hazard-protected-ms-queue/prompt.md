# Hazard-protected lock-free sentinel queue

## Model

`Proc` contains exactly two worker threads. `Node` is a finite set of at least
three reusable physical addresses. `Value` is a finite nonempty set. `None` is
outside both `Node` and `Value`, and `Empty` is a distinct pop result.
`MaxPush` and `MaxPop` are positive per-thread operation bounds.

The queue is a singly linked chain with a sentinel at its head. The shared tail
may name the real tail or lag exactly one link behind it. Memory is sequentially
consistent and individual reads, writes, and successful compare-and-swap
updates are atomic.

Use these exact public type aliases:

```tla
Phases == {
  "idle",
  "pushProtectTail", "pushValidateTail", "pushReadNext", "pushCAS", "pushFinish",
  "popProtectHead", "popValidateHead", "popReadNext", "popProtectNext",
  "popValidateNext", "popReadTail", "popCAS", "popEmpty", "popRetire",
  "scan"
}
Addr == Node \cup {None}
MaybeValue == Value \cup {None}
PopResult == Value \cup {Empty, None}
```

The phase values are exact quoted TLA+ strings. `None` and `Empty` are the
supplied unquoted model-value sentinels.

## State

Expose exactly the following state:

- `phase \in [Proc -> Phases]`, each thread's fine-grained control phase;
- `head \in Node`, `tail \in Node`, and `chain \in Seq(Node)`, where `chain`
  lists distinct physical addresses from the current sentinel through the real
  tail;
- `allocated`, `payload`, `next`, and `generation` for the finite allocator;
- two published slots per thread, `hazardPrimary` and `hazardNext`;
- `savedHead`, `savedHeadGen`, `savedTail`, `savedTailGen`, `savedNext`, and
  `savedNextGen`;
- `newNode`, `pendingValue`, and `result` for active operations;
- per-thread `retired`, `scanCandidates`, `scanRemaining`, and `scanSeen`;
- completed-operation counters `pushes` and `pops`;
- `contents`, the abstract FIFO values after the sentinel.

Initially one nondeterministically selected address is allocated as the
sentinel at generation one, both pointers and the one-element chain name it,
all other addresses are free at generation zero, all links and payloads are
`None`, counters are zero,
hazard and saved slots are empty, and both threads are idle.

Saved observations are sticky diagnostic state. `savedHead`, `savedHeadGen`,
`savedTail`, `savedTailGen`, `savedNext`, and `savedNextGen` change only when
the corresponding protect/read transition explicitly saves a new observation;
retry and completion transitions do not reset them. Thus, “clear protection”
means clearing the relevant hazard slot, and “clear pending state” means
clearing `newNode` and `pendingValue`; neither phrase includes saved
observations. Variables not explicitly changed by a transition remain
unchanged.

## Push transitions

Expose `BeginPush(p, v)`. It rejects arguments outside their domains, requires
an idle thread below its bound, nondeterministically allocates a free address,
increments that address's generation, initializes its payload and null link,
and remembers it without changing the queue.

Expose `ProtectTail(p)`, `ValidateTail(p)`, and `ReadTailNext(p)`.
Protection publishes the currently observed tail address and saves its
generation. Validation succeeds only if shared tail still names the same
allocated address at the same generation; otherwise it clears the protection
and retries. Only a validated thread may read that node's next link.

Expose `PushCAS(p)`. If the validated tail's next link is non-null, the thread
helps shared tail forward and retries. If the link is null, it atomically links
its fresh node. This successful link is the push linearization point: append the
node to `chain` and its value to `contents`. A changed observation causes a
retry without a linearization.

Expose `FinishPush(p)`. It makes a best-effort tail swing to the linked node,
clears local protection and pending state, increments `pushes[p]`, and returns
the thread to idle. Failure of that cleanup swing does not undo the push.

## Pop transitions

Expose `BeginPop(p)`, `ProtectHead(p)`, `ValidateHead(p)`, and
`ReadHeadNext(p)`. Head protection uses the primary slot and saves both address
and generation. A thread may dereference the protected head only after shared
head, allocation, and generation all validate.

Expose `ProtectNext(p)` and `ValidateNext(p)`. The thread publishes the saved
next address in its second slot. Validation rechecks the protected head and its
link and, for a non-null next address, verifies allocation and the saved
generation. Failure clears both hazards and retries from head protection. A
null next address is valid and represents an empty queue at that observation.

Expose `ReadTail(p)` and `PopCAS(p)`. After validation the thread snapshots
tail. If head equals tail while next is non-null, it helps tail forward and
retries. If head differs from tail and next is non-null, it atomically advances
head and removes the first value from `contents`; this is the nonempty-pop
linearization point, and the returned value is the new sentinel's payload.
Changed observations retry. A validated null next moves to empty completion.

Expose `FinishEmpty(p)` and `RetireHead(p)`. Empty completion returns `Empty`
without retiring a node. After a successful nonempty pop, `RetireHead` adds the
detached old sentinel to only the remover's retired set; tail must no longer
name it. Both completions clear hazards, increment `pops[p]`, and return idle.

## Reclamation transitions

Expose `BeginScan(p)` for an idle thread with retired nodes.
It freezes those currently retired nodes in `scanCandidates[p]`, initializes an
empty hazard snapshot, and marks every worker as unobserved.
Expose `ObserveHazards(p, q)`, which rejects identities outside `Proc` and
atomically samples both current slots of exactly one unobserved thread `q`.
Different threads are observed in separate transitions, so the completed
snapshot need not have existed at one instant.

Expose `Reclaim(p, n)` after all workers were observed. It may reclaim only a
node in the scan's frozen candidate batch that is absent from the completed
`scanSeen[p]` snapshot.
Reclamation removes the address from `allocated` and the retired set and clears
its payload and link. It also removes the address from
`scanCandidates[p]`: that set is initialized from a frozen batch at scan start
and then acts as the remaining-candidate work set. Expose `FinishScan(p)`,
which ends a completed scan even when some protected retired nodes remain; the
finish action then clears that scan's candidate, remaining-worker, and seen
sets.

A hazard published after its slot was observed may briefly name a now-free or
reused address. This is permitted before validation, but the thread must not
dereference it; allocation or generation mismatch forces retry. Reallocation
always increments generation.

## Faults and fairness

There are no crashes, lost writes, spontaneous pointer changes, or allocator
failures while a free address exists. Threads may pause in unfair diagnostic
executions while their hazards remain visible.

Use weak fairness for each thread's enabled program steps, including the finite
steps of a begun scan. Fairness does not make a failed compare-and-swap succeed
and does not allow dereference before validation.

## Properties

`TypeOK` gives exact finite types. `Safety` implies:

- `chain` is duplicate-free, begins at `head`, follows every `next` link, and
  ends at the unique null link;
- tail is the last or penultimate chain address;
- `contents` equals the payload sequence after the sentinel;
- linked, pending, detached, retired, and free address ownership is consistent;
- retired nodes are unreachable, and completed scan snapshots prevent
  reclamation of observed hazards;
- every dereference phase has matching validated address and generation;
- counters, results, and abstract linearization changes are balanced.

`Liveness` says every begun bounded push, pop, or scan eventually returns to
idle under the stated fairness. `StateConstraint` supplies the finite
generation bound implied by the operation limits.

## Observable interface and deliverables

Define these exact parameterized actions:

`BeginPush(p, v)`, `ProtectTail(p)`, `ValidateTail(p)`,
`ReadTailNext(p)`, `PushCAS(p)`, `FinishPush(p)`, `BeginPop(p)`,
`ProtectHead(p)`, `ValidateHead(p)`, `ReadHeadNext(p)`,
`ProtectNext(p)`, `ValidateNext(p)`, `ReadTail(p)`, `PopCAS(p)`,
`FinishEmpty(p)`, `RetireHead(p)`, `BeginScan(p)`,
`ObserveHazards(p, q)`, `Reclaim(p, n)`, and `FinishScan(p)`.

Define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`. Submit `Solution.tla`, `Solution.cfg`, `submission.json`,
and only declared helper modules.
