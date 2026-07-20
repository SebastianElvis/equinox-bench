# Model

Model a one-resource coordination service with finite, disjoint nonempty sets
`Server` and `Client`. Servers may crash and recover. Clients do not crash in
this abstraction, but may pause for an arbitrary duration. Every participant
has a monotonically increasing physical clock. A common unobservable real time
and every local clock remain within the inclusive integer bound `Drift`.

`LeaseSpan` is the duration placed on every server grant. It is strictly
greater than twice `Drift`. Fencing tokens are positive integers no greater
than `MaxFence`. Time values range from zero through `MaxTime`.

# State

Use the exact public alias `Actor == Server \cup Client`.

For each client, record a phase from exactly `"idle"`, `"collecting"`,
`"active"`, or `"renewing"`; its attempted fencing token; the servers whose
responses belong to the current phase; the returned server deadlines; and its
conservative local lease deadline. Record the set of clients that have
activated but not relinquished.

For each server, persist the grantee, fencing token, and server-clock deadline
of its current grant. Record which servers are up. The protected resource
persists the greatest fencing token it has accepted and a per-client count of
accepted uses.

# Communication

Communication is abstracted as explicit grant-response actions. Responses may
arrive in any order. A response belongs only to the client's current
acquisition or renewal phase. There are no Byzantine failures, forged
responses, or replay of an old response as if it were new. A server may
nevertheless process a fresh retry of the same renewal request: each
`RenewGrant` is a new extension, not a duplicate delivery.

A set is a quorum exactly when it is a subset of `Server` and contains strictly
more than half the servers.

# Transitions

`BeginAcquire(c, f)` starts acquisition for idle client `c` using positive
fencing token `f`. It clears that client's responses and deadline.

`Grant(s, c)` is enabled for an up server and a collecting client only after
the server's previous grant has expired according to the server's own clock.
The attempted token must be strictly greater than the server's persisted
token. The server persists the client, token, and deadline equal to its current
clock plus `LeaseSpan`; the response records that exact deadline.

`Activate(c)` requires a quorum of acquisition responses. Let `m` be the
minimum returned server deadline. The client's deadline becomes
`m - 2 * Drift`, which must be strictly later than the client's current clock.
The client enters the active set and phase.

`BeginRenew(c)` starts renewal only for a currently valid active client and
clears its current responses.

`RenewGrant(s, c)` extends an up server's unexpired grant only when its
persisted grantee and token exactly match the renewing client and that client's
attempt. It records a new deadline equal to the server clock plus `LeaseSpan`.
The action remains permitted when `s` is already in that client's current
response set; in that case it replaces `responseUntil[c][s]` with the new
returned deadline while set membership remains unchanged.

`FinishRenew(c)` requires a quorum of renewal responses and installs the same
conservative minimum-minus-two-drift deadline as activation, again strictly in
the future on the client clock.

`Use(c)` models delivery at the protected resource of an operation that the
client may have issued before pausing. It requires that `c` was activated, has
not relinquished, and remains in either the `"active"` or `"renewing"` phase,
but it deliberately does not re-check the client's local clock: the delivery
may occur after lease expiry. The resource accepts the operation only when the
client's token is at least the resource's persistent greatest token. It then
persists that token and increments exactly `c`'s use count. Thus, after an
operation under a newer token has arrived, a delayed operation from an older
holder is rejected even if that holder never observed its expiry.

`Relinquish(c)` removes an active or renewing client from the active set,
returns it to `"idle"`, and clears its responses and deadline. Server grants
are not erased.

`Tick(a)` increments exactly one participant clock, provided the increment
keeps it within `Drift` ahead of real time and within `MaxTime`.
`AdvanceReal` increments real time, provided no participant clock would then
be more than `Drift` behind. It changes no local clock.

`Crash(s)` removes an up server. `Recover(s)` restores it without changing any
persisted grant.

# Faults

Servers are crash-recovery with stable grant state. Crashes do not erase a
grantee, token, or deadline. A quorum of suitable up servers is required for
acquisition and renewal. Clients can pause past their local deadlines. A
paused client remains in the historical `active` set and cannot begin renewal
or issue a new protected operation, but delivery of an operation issued before
the pause is still represented by `Use` and may occur after expiry. The
resource's fencing check, not a second client-clock check, decides whether
that delayed delivery is accepted.

# Fairness

Weak fairness applies to every grant, renewal-grant, activation, and
finish-renewal action. Time, crashes, recovery, client requests, use, and
relinquishment are not fair.

The liveness obligation is conditional. During acquisition, an up server is
ready for the attempt either while its old grant is expired and its token is
lower, or after it has returned a still-matching response for that attempt.
For each particular quorum, if a collecting client has that ready quorum, the
protocol must eventually either activate the client or cease to have that
same quorum ready. Consequently, a client that continuously retains one fixed
ready quorum eventually becomes active; a later crash, token supersession, or
loss of readiness at a member of that quorum discharges its premise. Merely
rotating availability among different quorums does not create an
unconditional progress promise under per-action weak fairness.

# Properties

`TypeOK` checks every declared domain, disjointness and nonemptiness of role
sets, the clock-drift relation, legal grant records, and parameter bounds.

`Safety` includes `TypeOK`; at most one client with an unexpired conservative
deadline may be active; every accepted resource use is protected by the
greatest fencing token seen by the resource; and every live client deadline is
justified by a quorum of matching persisted-or-returned grants.

`Liveness` states the conditional acquisition progress property described
above.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and liveness properties
remain authoritative.

# Observable Interface

Expose exactly these variables with these types:

- `realTime`: `0..MaxTime`
- `clock`: `[Actor -> 0..MaxTime]`
- `phase`: `[Client -> {"idle", "collecting", "active", "renewing"}]`
- `attemptFence`: `[Client -> 0..MaxFence]`
- `responses`: `[Client -> SUBSET Server]`
- `responseUntil`: `[Client -> [Server -> 0..(MaxTime + LeaseSpan)]]`
- `deadline`: `[Client -> 0..(MaxTime + LeaseSpan)]`
- `active`: `SUBSET Client`
- `up`: `SUBSET Server`
- `grantOwner`: `[Server -> Client \cup {NoClient}]`
- `grantFence`: `[Server -> 0..MaxFence]`
- `grantUntil`: `[Server -> 0..(MaxTime + LeaseSpan)]`
- `resourceFence`: `0..MaxFence`
- `uses`: `[Client -> 0..MaxUse]`

Expose exactly these parameterized action names and signatures:
`BeginAcquire(c, f)`, `Grant(s, c)`, `Activate(c)`, `BeginRenew(c)`,
`RenewGrant(s, c)`, `FinishRenew(c)`, `Use(c)`, `Relinquish(c)`, `Tick(a)`,
`AdvanceReal`, `Crash(s)`, and `Recover(s)`.

You may add auxiliary variables and helper operators, but must not rename or
omit the observable variables or actions.

# Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. The module must
define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`,
`StateConstraint`, and `Symmetry`. `StateConstraint` must retain every state
within the declared finite domains; it may impose only state-space bounds that
do not remove any transition required above. `Symmetry` must be the union of
the permutation sets for `Server` and `Client`; the supplied exhaustive
configurations use it only for state-space reduction. Direct TLA+ and PlusCal
are both permitted; PlusCal will be translated before scoring.
