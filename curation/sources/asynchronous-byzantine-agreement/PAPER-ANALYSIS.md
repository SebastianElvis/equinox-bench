# Bracha–Toueg Figure 3 analysis

## System model

The paper assumes a fully connected asynchronous message-passing system.
Correct processes follow the protocol; malicious processes may send false or
inconsistent messages. A fair scheduler and eventual correct communication
support liveness. The asynchronous Byzantine Agreement broadcast is possible
exactly below the one-third malicious threshold.

## Figure 3

For a value `i`, a process sends ECHO after its first direct initial message,
after strictly more than `(n+k)/2` ECHOs, or after `k+1` READYs. After the
ECHO/READY amplification condition it sends READY. It decides after `2k+1`
READY messages. Only the first message of a given type from an identity is
counted.

The integer threshold used by the artifact,
`(N+T+2) div 2`, is exactly the smallest integer strictly greater than
`(N+T)/2`.

## Theorem boundary

Theorem 6 establishes:

- if the transmitter is correct, all correct processes decide its value;
- if the transmitter is malicious, either no correct process decides or all
  correct processes decide the same value.

The proof uses ECHO-quorum intersection to prevent correct READY messages for
different values and `2k+1` READYs to guarantee at least `k+1` correct READY
senders. Those correct senders cause every correct process to amplify READY
and decide.

The benchmark isolates one value. Within that projection, the second clause is
the relay property. Full cross-value agreement requires composing symmetric
instances or retaining a value-indexed state and is deliberately outside this
task.

The benchmark's per-action and per-channel weak fairness is a deterministic
operational strengthening. The paper instead formulates fairness
probabilistically, while the pinned artifact applies weak fairness to an
existential aggregate of correct actions.
