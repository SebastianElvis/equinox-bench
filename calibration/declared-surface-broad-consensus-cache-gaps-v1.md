# Broad-SANY adapter gaps: Multi-Paxos, Paxos, cache, and etcd/Raft

Date: 2026-07-21

## Scope and result

These four frozen reports continue the deterministic broad-surface scan. Each
selected root is parser supported, imports a finite configuration, has no
semantic contract, and passes the source-grounded `Init`/`Next` export
preflight. Each stops before semantic equivalence at a configuration-adapter
boundary:

- `practical-smr-multipaxos` needs finite bindings for the root constants
  `Reads`, `Replicas`, and `Writes`; its configuration also substitutes
  `MaxBallot <- ConstMaxBallot`.
- `paxos-model-checker` needs the self-model-value binding `None = None` while
  also carrying both an ordinary `Ballot <- MCBallot` substitution and the
  instance-scoped `Ballot <-[Voting] MCBallot` substitution. The latter makes
  the binding environment materially different from a flat constant map.
- `write-through-cache-refinement` needs finite bindings for `Adr`, `NoVal`,
  `Proc`, `QLen`, and `Val`, in addition to the `Send`, `Reply`, and
  `InitMemInt` operator substitutions used by its refinement model.
- `etcd-raft-model-checking` needs 17 root-level finite bindings spanning
  server identities and sets, the nil value, roles, log-entry tags, and RPC
  message tags; its operator substitutions must remain intact as well.

Every report is `diagnostic_only`, classifies exactly one task as
`infrastructure_error`, and retains `official_pass: null`. These are frozen
adapter requirements, not benchmark or agent scores, and none is eligible for
semantic-gold promotion.

## Reproduction

Validate the source/config hashes, ordered selection evidence, and diagnostics
without rerunning TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-multipaxos-unbound-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-paxos-unbound-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-cache-unbound-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-etcd-unbound-v1.json --check
```
