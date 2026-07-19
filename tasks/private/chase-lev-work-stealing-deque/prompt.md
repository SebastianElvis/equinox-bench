# Bounded dynamic circular work-stealing deque

## Model

`Proc` contains at least two threads. `Owner` is its distinguished deque owner;
every other thread is a thief. `Item` is a nonempty finite set. `None` and
`Empty` are distinct model values outside the participant and item sets.
`MaxOps` is a positive bound on each global kind of completed operation.

This task is a sequentially consistent behavioral abstraction of a dynamic
circular work-stealing deque. The owner alone pushes and pops at the bottom.
Thieves steal at the top. Logical indices are monotone natural numbers and are
mapped into storage with remainder by the current capacity. `InitialCapacity`
is exactly 2 and `MaxCapacity` exactly 4. One atomic abstract growth from two to
four cells represents allocation, copying the live logical interval, and
publishing a new backing array. Logical indices do not change. Growth copies
every live item from `i % InitialCapacity` to `i % MaxCapacity`; every other
physical cell retains its old, possibly stale, value.

The exact phase strings are `idle`, `pushReady`, `pushPublish`, `popRead`,
`popClaim`, `popFinish`, `stealTop`, `stealBottom`, `stealItem`,
`stealClaim`, and `stealFinish`.

## State

Use these exact public aliases and TLA+ set expressions:

- `Phases == {"idle", "pushReady", "pushPublish", "popRead", "popClaim",
  "popFinish", "stealTop", "stealBottom", "stealItem", "stealClaim",
  "stealFinish"}`;
- `Results == Item \cup {None, Empty}`; and
- `Indices == 0..(MaxCapacity - 1)`.

The required observable variables have these exact types:

- `phase \in [Proc -> Phases]`;
- `top`, `bottom`, and `growthTop` are in `Nat`;
- `capacity \in {InitialCapacity, MaxCapacity}`;
- `slots \in [Indices -> Item \cup {None}]`;
- `contents \in Seq(Item)`;
- `pending \in Item \cup {None}`;
- `result \in [Proc -> Results]`;
- `savedTop`, `savedBottom \in [Proc -> Nat]`;
- `savedItem \in [Proc -> Item \cup {None}]`;
- `pushes`, `pops`, `steals`, and `begunSteals` are in `0..MaxOps`; and
- `grown \in BOOLEAN`.

`top` is the oldest live logical index. `bottom` is normally one past the
newest published logical index. During an owner pop it may already be
decremented while a thief is racing for the same final item. `capacity` is
either two or four. `slots` maps every physical index `0..MaxCapacity-1` to an
item or `None`; non-live cells deliberately retain stale values.

`contents` is the exact live logical deque from oldest to newest. Outside
`popClaim`, its length is `bottom - top`. During `popClaim`, the reserved
newest item remains in `contents`: if `top <= bottom`, its length is
`bottom - top + 1`. A thief that wins the final-item race transiently makes
`top = bottom + 1` and `contents` empty until the owner normalizes bottom.
Every live element `i` is stored at physical index
`(top + i - 1) % capacity`. `pending` contains
the owner push value only in `pushReady` or `pushPublish`.

`savedTop`, `savedBottom`, and `savedItem` are sticky per-thread observations:
later steps overwrite only the relevant entry, and finishing an operation does
not clear them. `result[p]` is also sticky after completion; beginning an
operation resets that thread's result to `None`. It becomes an item on success
or `Empty` on an empty observation or lost last-item race.

`pushes`, `pops`, and `steals` count respectively published pushes, completed
owner pop attempts, and completed thief attempts. Empty and lost-race attempts
count. Each is bounded by `MaxOps`. Observable `begunSteals` counts reservations
made by `BeginSteal`, never decreases, and satisfies
`steals <= begunSteals <= MaxOps`; this prevents multiple active thieves from
later overflowing the completed bound. `grown` is initially false and becomes
true exactly when capacity becomes four.
`growthTop` is initially zero; `Grow` records the current logical top in it,
and that observation remains sticky.

Initially all threads are idle, both logical indices and all counters are zero,
capacity is two, every slot is `None`, `contents` is empty, observations are
zero or `None`, results and pending are `None`, and `grown` is false.

## Communication

All shared reads, writes, and compare-and-swap effects are represented by
guarded atomic actions under sequential consistency. Array memory reclamation
is outside this bounded abstraction: `Grow` represents a safe atomic
publication of the copied array. Circular addressing and stale-slot retention
remain observable.

## Transitions

- `BeginPush(v)` is owner-only. It requires an idle owner, remaining push
  budget, and `bottom - top < capacity - 1`, reserving one cell to distinguish
  full from empty. It enters `pushReady`, saves `v` in `pending`, and clears
  the owner's result.
- `Grow` is owner-only, requires the owner idle, remaining push budget,
  capacity two, and exactly one live item (`bottom - top = capacity - 1`).
  It copies every live logical item to its modulo-four location, changes
  capacity to four, sets `grown` true, and records current top in `growthTop`.
  Other stale cells are retained. It does not begin or count an operation and
  may race with thieves.
- `WriteBottom` stores `pending` at `bottom % capacity` and moves the owner to
  `pushPublish`; it does not publish the item or change logical contents.
- `PublishBottom` requires `pushPublish`. It increments `bottom`, appends the
  pending item to `contents`, increments `pushes`, clears `pending`, and
  returns the owner idle.
- `BeginPop` is owner-only and requires an idle owner and remaining pop
  budget. It enters `popRead` and clears the owner's result.
- `ReadPop` on an empty deque saves equal top and bottom, saves no item,
  records `Empty`, and enters `popFinish` without changing `bottom`. Otherwise
  it first decrements shared `bottom`, then saves that new bottom, the current
  top, and the circular slot at the decremented bottom, and enters `popClaim`.
- `ClaimPop` classifies the operation using the observations made by
  `ReadPop`. If saved top is below saved decremented bottom, the pop observed
  multiple items: it removes the reserved newest item and succeeds without
  changing current top, even if a thief meanwhile removed every older item.
  If saved top equals saved bottom, it observed the last item: the owner
  succeeds only when current top still equals saved top, atomically increments
  top, and normalizes bottom to the new top. Otherwise a thief won that
  last-item CAS; the owner returns `Empty` and normalizes bottom to current
  top. Every branch enters `popFinish`; stale slots are not cleared.
- `FinishPop` requires `popFinish` and no pending push. It returns the owner
  idle and increments `pops`.
- `BeginSteal(p)` applies only to a non-owner idle thread while fewer than
  `MaxOps` steal attempts have begun. It reserves one attempt, enters
  `stealTop`, and clears only `result[p]`.
- `ReadStealTop(p)` snapshots shared top in `savedTop[p]` and enters
  `stealBottom`.
- `ReadStealBottom(p)` snapshots shared bottom. If saved top is below current
  bottom it enters `stealItem`; otherwise it records `Empty` and enters
  `stealFinish`.
- `ReadStealItem(p)` reads `slots[savedTop[p] % capacity]` and enters
  `stealClaim`.
- `ClaimSteal(p)` succeeds exactly when current shared top still equals saved
  top and saved top was below that thief's saved bottom snapshot. Success
  increments top,
  removes the oldest element of `contents`, and returns the saved item.
  Otherwise it returns `Empty`. Both branches enter `stealFinish`.
- `FinishSteal(p)` returns the thief idle and increments `steals`.

No other transition is allowed. In particular, writing a bottom cell is not
publication, a thief cannot use a stale top after another claimant advances
it, and owner and thief cannot both obtain the final item.

## Faults

There are no crashes, weak-memory reorderings, spurious CAS success, or unsafe
array reclamation. Arbitrary pauses and races arise from interleaving and
stuttering.

## Fairness

Weak fairness applies to every continuation step of a begun push, pop, or
steal. Starting a new operation and `Grow` are not fair. With these obligations
every begun operation returns its participant to `idle`. Without claim
fairness, a thief can remain after reading a live slot; without owner-claim
fairness, an owner can remain in the last-item race.

## Properties

`TypeOK` states the exact bounded types. `Safety` requires the logical length
and every live circular slot to match `contents`, capacity and `grown` to
agree, only thieves to use steal phases, only the owner to use push phases, and
saved steal bounds to be coherent.

`Liveness` requires every participant that has left `idle` eventually to
return to `idle`.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and liveness properties
remain authoritative.

## Observable Interface

Expose exactly these observable variables, allowing arbitrary auxiliaries:

`phase`, `top`, `bottom`, `capacity`, `slots`, `contents`, `pending`, `result`,
`savedTop`, `savedBottom`, `savedItem`, `pushes`, `pops`, `steals`,
`begunSteals`, `grown`, and `growthTop`.

Expose these actions with exactly the stated signatures:

`BeginPush(v)`, `Grow`, `WriteBottom`, `PublishBottom`, `BeginPop`, `ReadPop`,
`ClaimPop`, `FinishPop`, `BeginSteal(p)`, `ReadStealTop(p)`,
`ReadStealBottom(p)`, `ReadStealItem(p)`, `ClaimSteal(p)`, and
`FinishSteal(p)`.

Expose `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and
`StateConstraint`.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, optional local helper modules, and
`submission.json`. Direct TLA+ and PlusCal are accepted; translated PlusCal
must expose the same observable API.
