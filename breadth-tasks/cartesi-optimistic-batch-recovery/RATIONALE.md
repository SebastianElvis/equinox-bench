# Cartesi optimistic batch recovery

## What it is

This upstream historical model explores an optimistic alternative that keeps
serving while L1 inclusion and recovery interleave. It exposes the zombie
batch counterexample that motivated Silver-only staleness detection and the
eventual move to preemptive recovery.

## Why it is chosen

This is a genuine upstream semantic variant, not a paraphrase: concurrent
service, wallet-nonce competition, recovery, and scheduler processing coexist
in the transition system. Pairing it with the preemptive design tests whether
agents capture the operational difference between two closely related
recovery strategies.

Taxonomy caveat: this is a distributed sequencer recovery protocol rather than
shared-memory recoverability. It is counted as one of the benchmark's allowed
genuinely different semantic variants.

## References

- [Pinned upstream root](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/optimistic.tla)
- [Pinned upstream configuration](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/optimistic.cfg)
- [Pinned variant rationale and counterexample](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/docs/recovery/history/README.md)
- [Pinned Apache-2.0 license](https://github.com/cartesi/sequencer/blob/6dc4f59615830943f9f56e01005ca8f062e81171/LICENSE)
