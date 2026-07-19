# Bounded fenced owner/thief circular deque

## Model

`Proc` is a finite set with at least two opaque participants. `Owner` is its
distinguished owner and every other participant is a thief. `Item` is a
nonempty finite set. `None` and `Empty` are distinct values outside both
`Proc` and `Item`. `Capacity` is exactly three. `MaxOps` is a positive bound
on each kind of completed operation.

The machine follows total-store-order (TSO). Each participant has a FIFO store
buffer supplied by the local `TSO` module. Ordinary owner writes enter that
buffer before becoming globally visible. `Flush(p)` nondeterministically
applies and removes only the oldest buffered write of `p`. Loads read global
memory; no buffer forwarding is needed by this protocol because the sole
owner load after an owner store is separated by a full fence. A full fence
passes only when the issuing buffer is empty. Compare-and-swap on the global
top index is atomic and cannot spuriously succeed.

The exact phase strings are `idle`, `pushSlot`, `pushBottom`,
`pushDrain`, `popBottom`, `popFence`, `popTop`, `popClaim`, `popFinish`,
`stealTop`, `stealBottom`, `stealItem`, `stealClaim`, and
`stealFinish`.

## State

Use these exact public aliases and TLA+ set expressions:

- `Thief == Proc \ {Owner}`;
- `Index == 0..(Capacity - 1)`;
- `Bound == 2 * MaxOps`;
- `Phases == {"idle", "pushSlot", "pushBottom", "pushDrain", "popBottom",
  "popFence", "popTop", "popClaim", "popFinish", "stealTop",
  "stealBottom", "stealItem", "stealClaim", "stealFinish"}`; and
- `Results == Item \cup {None, Empty}`.

The required observable variables have these exact types:

- `phase \in [Proc -> Phases]`;
- `memTop`, `memBottom \in 0..Bound`;
- `memSlots \in [Index -> Item \cup {None}]`;
- `storeBuffer \in [Proc -> Seq(TSO!Write(Item, None, Index, Bound))]`;
- `contents \in Seq(Item)`;
- `pending \in Item \cup {None}`;
- `result \in [Proc -> Results]`;
- `savedTop`, `savedBottom \in [Proc -> 0..Bound]`;
- `savedItem \in [Proc -> Item \cup {None}]`;
- `pushes`, `pops`, `steals`, `begunSteals \in 0..MaxOps`; and
- `fences \in [Proc -> 0..Bound]`.

`memTop` and `memBottom` are globally visible monotone logical indices.
Normally they delimit the published interval. During an owner pop,
`memBottom` may already be decremented while the reserved last element remains
logically present. `memSlots` maps physical indices `0..Capacity-1` to an item
or `None`; logical index `i` uses `i % Capacity`. Non-live cells retain stale
values.

`storeBuffer[p]` is a FIFO sequence of records defined by the supplied
memory-model module. A slot record has kind `slot`; a bottom record has kind
`bottom`. Correct executions never buffer stores for thieves and contain at
most two pending owner records.

`contents` is the exact globally published deque, oldest first. Normally its
length is `memBottom - memTop`. After the owner's bottom decrement has flushed
and until its claim, the reserved newest item remains in `contents`, so its
length is `memBottom - memTop + 1` unless a thief has already taken the final
item. `pending` is the push value throughout the four push continuation
phases and is `None` otherwise.

The per-participant maps `result`, `savedTop`, `savedBottom`, and `savedItem`
are sticky observations. Beginning an operation clears only that
participant's result. A successful removal returns an item; an empty view or
lost final-item race returns `Empty`. `pushes`, `pops`, and `steals` count
completed attempts. `begunSteals` reserves the global bounded thief-attempt
budget. `fences[p]` counts full fences passed by `p`.

Initially every participant is idle; indices, counters, and fence counts are
zero; every buffer and `contents` is empty; every slot is `None`; observations
are zero or `None`; and results and `pending` are `None`.

## Communication

The owner alone accesses the bottom end. Thieves access the top end.
Publication of a push is a buffered bottom write and becomes visible only
when that write flushes. The slot store and bottom publication enter the same
FIFO in that order, so publication cannot become globally visible first. An
owner pop buffers the decremented bottom and cannot load top until the
decrement flushes and its full fence passes. TSO load ordering makes a thief
load top, then bottom, then the selected slot without a hardware fence.
Final-item ownership is decided by a single atomic compare-and-swap on global
top.

## Transitions

- `BeginPush(v)` is owner-only. It requires the owner idle, an empty owner
  buffer, remaining push budget, and fewer than `Capacity-1` live elements.
  It records `v`, clears the owner result, and enters `pushSlot`.
- `BufferPushSlot` appends the pending value's circular slot record and enters
  `pushBottom`.
- `Flush(p)` applies and removes the oldest local record. A slot record updates
  only its addressed cell. A bottom record updates global bottom. If that
  bottom value is exactly one greater than the prior value, the already
  visible addressed slot is appended to `contents`; a decrement does not yet
  remove the reserved element.
- `BufferPushBottom` accepts either the matching slot record as the sole
  pending owner store or an empty buffer after that record already flushed and
  made the pending item visible in its circular cell. It appends
  `memBottom+1` and enters `pushDrain`.
- `FinishPush` requires the publication buffer to have drained. It clears
  `pending`, returns the owner idle, and increments `pushes`.
- `BeginPop` is owner-only and requires idle, an empty owner buffer, and
  remaining pop budget. It clears the owner result and enters `popBottom`.
- `BufferPopBottom` first compares the current global indices. If
  `memBottom = memTop`, it takes an exact empty snapshot: it sets the owner's
  `savedTop` to the current `memTop`, sets the owner's `savedBottom` to the
  current `memBottom`, sets the owner's `savedItem` to `None`, returns
  `Empty`, leaves the store buffer unchanged, and enters `popFinish`.
  Otherwise it buffers `memBottom-1`, saves that decremented value in the
  owner's `savedBottom`, leaves the owner's `savedTop` and `savedItem`
  unchanged until `ReadPopTop`, and enters `popFence`.
- `PassPopFence` requires the decrement to have drained, increments the owner
  fence count, and enters `popTop`.
- `ReadPopTop` saves global top and the circular slot at the saved decremented
  bottom, then enters `popClaim`.
- `ClaimPop` uses the saved observations. If saved top is below saved bottom,
  it returns and removes the reserved newest item without changing top. If
  they are equal, it succeeds only when current global top still equals the
  saved top, atomically increments top, normalizes bottom to the new top, and
  empties `contents`. If a thief already advanced top, it returns `Empty` and
  normalizes bottom to current top. If saved top is already greater than saved
  bottom because a thief won before the owner's top load, it also returns
  `Empty` and normalizes bottom without attempting a claim. It then enters
  `popFinish`.
- `FinishPop` returns the owner idle and increments `pops`.
- `BeginSteal(p)` applies only to an idle thief with an empty local buffer and
  remaining global begun-steal budget. It reserves one attempt, clears that
  result, and enters `stealTop`.
- `ReadStealTop(p)` saves global top and enters `stealBottom`; TSO preserves
  this load before the following bottom load.
- `ReadStealBottom(p)` saves global bottom. A nonempty saved interval enters
  `stealItem`; otherwise it returns `Empty` and enters `stealFinish`.
- `ReadStealItem(p)` saves the circular slot at the saved top and enters
  `stealClaim`.
- `ClaimSteal(p)` succeeds exactly when current global top still equals saved
  top and saved top is below saved bottom. It atomically increments top,
  removes the oldest `contents` element, and returns the saved item.
  Otherwise it returns `Empty`. Both outcomes enter `stealFinish`.
- `FinishSteal(p)` returns the thief idle and increments `steals`.

No other transition is allowed. In particular, a bottom publication cannot
overtake its slot store, the owner cannot read top before its decrement
drains, a thief cannot reverse its ordered top/bottom observation, and owner
and thief cannot both return the final item.

## Faults

There are no crashes, spurious compare-and-swap results, unsafe memory
reclamation, or non-TSO reorderings. Arbitrary pauses, stale observations, and
owner/thief races arise from interleaving and delayed FIFO flushing.

## Fairness

Weak fairness applies to every continuation step of every begun operation.
Starting an operation is not fair. Strong fairness applies separately to
`Flush(p)` for every participant. These obligations make every begun operation
complete and every nonempty store buffer eventually drain. Omitting flush
fairness may leave an owner permanently blocked at a fence or publication
drain.

## Properties

`TypeOK` states the exact bounded types. `Safety` requires the phase-sensitive
logical length and every live circular slot to match `contents`, only the owner
to have buffered stores, correct role phases, a pending value exactly during a
push, and coherent bounded counters.

`Liveness` requires every begun operation eventually to return its participant
to `idle` and every nonempty store buffer eventually to become empty.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and liveness properties
remain authoritative.

## Observable Interface

Expose exactly these observable variables, allowing arbitrary auxiliaries:

`phase`, `memTop`, `memBottom`, `memSlots`, `storeBuffer`, `contents`,
`pending`, `result`, `savedTop`, `savedBottom`, `savedItem`, `pushes`, `pops`,
`steals`, `begunSteals`, and `fences`.

Expose these actions with exactly the stated signatures:

`BeginPush(v)`, `BufferPushSlot`, `Flush(p)`, `BufferPushBottom`,
`FinishPush`, `BeginPop`, `BufferPopBottom`,
`PassPopFence`, `ReadPopTop`, `ClaimPop`, `FinishPop`, `BeginSteal(p)`,
`ReadStealTop(p)`, `ReadStealBottom(p)`,
`ReadStealItem(p)`, `ClaimSteal(p)`, and `FinishSteal(p)`.

Expose `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, optional local helper modules, and
`submission.json`. The supplied `TSO.tla` may be imported but not modified.
Direct TLA+ and PlusCal are accepted; translated PlusCal must expose the same
observable API.
