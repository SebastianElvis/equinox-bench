# Source replacement plan

## Purpose

This plan replaces selected tasks that fail the source-admission rules while
preserving the exact 90/60 domain split and every category quota.

The authoritative machine-readable plan is
[`replacement-plan-v1.yaml`](../registry/replacement-plan-v1.yaml). It is built
from the committed upstream-property and GitHub source audits by
[`build_replacement_plan.py`](../scripts/build_replacement_plan.py).

## Replacement invariant

For every replacement slot (s) and candidate (r):

\[
\operatorname{domain}(s) = \operatorname{domain}(r)
\quad\land\quad
\operatorname{category}(s) = \operatorname{category}(r).
\]

One candidate may fill only one slot. A task is replaced in the breadth slate
only after its replacement passes source import, dependency, license, SANY,
TLC, property, and prompt checks. It enters the official semantic benchmark
only after its bounded semantic binding also passes.

## Current state

| State | Tasks |
|---|---:|
| Original source-ineligible slots | 26 |
| Completed and prompt-ready replacements | 10 |
| Current source-ineligible slots | 16 |
| Ready candidates still awaiting import | 0 |
| Open source searches | 16 |

The ten completed replacements are recorded by the scored slate. The first
four are:

| Current slot | Replacement | Category |
|---|---|---|
| `abstract-thread-barrier` | Julia scheduler wakeup | Scheduling and barriers |
| `nonblocking-atomic-commit-state-model` | nbacg failure-sensitive atomic commit | Transactions and storage |
| `zookeeper-system-3-7` | SDP zero-trust access protocol | Reconfiguration and coordination |
| `zookeeper-zab` | cf1s one-step crash consensus | Consensus and SMR |

The next three replace CometBFT light-client gaps with Wasp Bracha reliable
broadcast, Wasp asynchronous verifiable secret sharing, and Evolv-BFT.
One-shot primary-backup replication and the Fortress Rollback input queue are
the eighth and ninth replacements.
TCP connection establishment is the tenth replacement.

TCP connection establishment remains a reserve for the coordination slot. The
SDP candidate is preferred because it has more interacting roles, explicit
attacker behavior, NAT and firewall state, and both safety and liveness checks.

## Open searches

| Category | Open slots |
|---|---:|
| Byzantine agreement and broadcast | 3 |
| Weak memory | 6 |
| Transactions, storage, replication, and consistency | 3 |
| Concurrent data structures | 1 |
| Election, membership, clocks, snapshots, and termination | 2 |
| Memory reclamation | 1 |

The open slots stay unfilled until a source passes every rule in
[`SOURCE-ADMISSION.md`](SOURCE-ADMISSION.md). Similar names, paper-only
algorithms, generated models, configs without meaningful properties, and
benchmark-authored repairs do not count.
