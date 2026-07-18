# Model

Model a distributed progress tracker for a computation with two logical stages,
`"low"` before `"high"`. `Node` is a finite nonempty set of processors.
Initially `InitialLow` records occupy the low stage and none occupy the high
stage. Every processor initially knows this exact occupancy.

Each processor may perform at most one bounded computation step. A step
consumes one existing low-stage record and produces one high-stage record.
Processors cannot observe the actual global occupancy directly. They accumulate
local changes and broadcast ordered incremental updates so every processor can
maintain a delayed but safe estimate.

# State

Expose `tokens`, the actual record count at the two stages; `pending`, each
processor's unsent signed delta; `pipe`, a reliable FIFO sequence of delta
updates for every ordered sender-receiver pair; `estimate`, every processor's
delayed signed occupancy estimate; and `used`, the processors that performed
their one bounded computation step.

Initially `tokens` maps `"low"` to `InitialLow` and `"high"` to zero. Every
`estimate` is the same map. Every pending delta is zero, every channel sequence
is empty, and `used` is empty.

# Communication and transitions

`Execute(n)` is enabled only for an unused declared processor while an actual
low-stage record exists. Atomically consume one low record, produce one high
record, add the corresponding signed changes to `pending[n]`, and mark `n`
used.

`AnnounceGain(n)` is enabled when `pending[n]` contains a positive high-stage
change. It broadcasts one update containing that complete positive component
and zero at the low stage: append the same update to every FIFO channel from
`n`, including its channel to itself, then remove that component from the
pending delta.

`AnnounceLoss(n)` is enabled only after `n` has no pending positive high-stage
component and still has a negative low-stage component. It broadcasts that
complete negative component with zero at the high stage to every receiver,
then removes it from the pending delta. This positive-before-negative ordering
is mandatory: a processor must never announce record consumption before it
has announced the causally supported production.

`Deliver(src, dst)` is enabled exactly when that ordered channel is nonempty.
Remove its oldest update and add the update componentwise to `estimate[dst]`.
Other channels and estimates do not change. Channels are reliable, FIFO,
duplicate-free, and may experience arbitrary finite delay. There are no
crashes, losses, retries, timeouts, Byzantine nodes, or membership changes.

# Fairness and properties

Give weak fairness to each processor's execution and both announcement actions,
and to delivery on every ordered channel. Eventually no further computation is
possible, all pending deltas are zero, and all channels are empty.

`TypeOK` enforces the exact domains above. `Safety` must include the accounting
identity: for every receiver, its estimate plus every sender's unsent delta and
all updates still queued toward that receiver equals the actual occupancy.
It must also ensure conservation of the total number of records and the
progress rule: if a receiver estimates that all stages at or below `"low"` are
vacant, the actual low stage is vacant and remains so.

The bounded model deliberately has one computation step per processor, but
does not weaken update ordering, reliable FIFO broadcast, delayed local views,
or the vacancy-safety argument. `StateConstraint` adds no semantic restriction.
`Symmetry` may permute processor identifiers.

# Observable interface

Expose exactly these variables:

`tokens`, `pending`, `pipe`, `estimate`, and `used`.

Expose exactly these actions:

`Execute(n)`, `AnnounceGain(n)`, `AnnounceLoss(n)`, and
`Deliver(src, dst)`.

Also define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`,
`StateConstraint`, and `Symmetry`.

# Deliverables

Submit module `Solution` in `Solution.tla`, a `Solution.cfg`, optional helper
modules, and `submission.json`. Direct TLA+ and translated PlusCal are accepted
when the generated module exposes this exact observable API.
