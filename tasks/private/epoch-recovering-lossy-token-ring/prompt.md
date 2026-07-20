# Model

Model `N` processes, where `N` is at least two. Use the exact public alias
`Proc == 0..(N - 1)`, coordinator `Coord == 0`, and successor operator
`Succ(p) == (p + 1) % N`. Thus the processes form one directed cycle.
`NoProc` is not a process.

There is at most one represented token: it is either held locally, is one
message in flight to a destination, or is absent because that message was
lost. Each token has a positive epoch at most `MaxEpoch`.

# State

Each process is exactly `"idle"`, `"waiting"`, or `"critical"`. Record the
local holder or `NoProc`, the destination of the in-flight token or `NoProc`,
the current epoch, the greatest epoch delivered to each process, and a bounded
coordinator timeout.

# Communication

Sending and delivery are separate atomic transitions. The channel has capacity
one because only the unique token can be in flight. It is unordered only in the
vacuous sense that it never contains two messages. A sent token is addressed
to the sender's ring successor.

An in-flight token may be dropped only before the final epoch. Delivery is not
duplicated and does not change the epoch.

# Transitions

`Request(p)` moves an idle process to waiting.

`Enter(p)` moves a waiting process to critical only if it locally holds the
token and its recorded delivered epoch equals the current epoch.

`Exit(p)` moves a critical process to idle without transferring the token.

`Send(p)` is enabled only for an idle local holder. It removes the local token
and creates the single in-flight token addressed to `Succ[p]`.

`Deliver(p)` requires that the in-flight token is addressed to `p`. It clears
the message, makes `p` the holder, records the current epoch at `p`, and resets
the timeout.

`Drop(p)` requires that the in-flight token is addressed to `p` and that the
current epoch is strictly below `MaxEpoch`. It clears the message and resets
the timeout, leaving no represented token.

`TickTimeout` increments the timeout only while neither a holder nor an
in-flight token exists.

`Regenerate(e)` is performed after the timeout reaches `MaxTimeout`. It
requires `e` to be exactly one greater than the current epoch and no greater
than `MaxEpoch`. It creates that epoch's token at `Coord`, records the new
epoch there, and resets the timeout.

# Faults

Only token messages fail, by loss. Processes do not crash. Loss can happen
finitely often because the final epoch cannot be dropped. The timeout is an
abstract, accurate detector: it advances only in states where the model has no
local or in-flight token.

# Fairness

Apply weak fairness to each `Enter(p)` and `Exit(p)`, strong fairness to each
`Send(p)` and `Deliver(p)`, and weak fairness to `TickTimeout` and each legal
`Regenerate(e)`. Requests and drops are not fair.

# Properties

`TypeOK` checks every declared state domain and constant assumption. `Safety`
includes `TypeOK`, mutual exclusion, the
requirement that a critical process is the current holder at the current
epoch, and exclusion of simultaneous local and in-flight representations.

`Liveness` says every waiting process eventually becomes critical. The finite
epoch bound, reliable final epoch, one-cycle topology, and stated fairness make
this obligation meaningful despite earlier message losses.

The evaluator executes candidate-authored `Safety` and `Liveness` as
diagnostics. Independent hidden properties remain authoritative.

# Observable Interface

Expose exactly these variables:

- `phase`: `[Proc -> {"idle", "waiting", "critical"}]`
- `holder`: `Proc \cup {NoProc}`
- `inFlight`: `Proc \cup {NoProc}`
- `epoch`: `1..MaxEpoch`
- `seenEpoch`: `[Proc -> 0..MaxEpoch]`
- `timeout`: `0..MaxTimeout`

Expose exactly these action signatures: `Request(p)`, `Enter(p)`, `Exit(p)`,
`Send(p)`, `Deliver(p)`, `Drop(p)`, `TickTimeout`, and `Regenerate(e)`.

You may add helper operators and auxiliary variables, but must not rename or
omit observable variables or actions.

# Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Define `Init`,
`Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, `StateConstraint`, and
`Symmetry`. Because numeric identities determine the ring and coordinator,
define `Symmetry` as the identity-only permutation set.
