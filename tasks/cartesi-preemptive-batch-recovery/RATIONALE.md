# Cartesi preemptive batch recovery

## What it is

This upstream model specifies the production recovery design for stale
sequencer batches: stop service, resolve wallet-nonce uncertainty, synchronize
the L1 view, cascade-invalid the doomed suffix, and open a replacement batch
at the scheduler's expected nonce.

## Why it is chosen

The source is implementation-linked and exceptionally well documented. Its
interactions among local batch state, L1 inclusion, scheduler acceptance,
nonce poisoning, flushing, and recovery make it a difficult multi-phase
formalization target.

Taxonomy caveat: this is a distributed sequencer recovery protocol, not
shared-memory recoverability. The finite model intentionally has terminal
behaviors, so upstream documents running TLC with deadlock checking disabled.

## References

- [Pinned upstream root](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/preemptive.tla)
- [Pinned upstream configuration](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/preemptive.cfg)
- [Pinned recovery design](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/README.md)
- [Pinned Apache-2.0 license](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/LICENSE)
