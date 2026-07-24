# one-shot-chain-replication

## What it is

This is an executable model of one client writing one value through a
crash-stop server chain. It models FIFO channels, local failure views, retry,
forwarding, and completion at the chain tail.

## Why it is chosen

The model combines replication, failures, changing topology, and client retry
in 36,774 reachable states. The upstream project supplies the complete state
machine, exact finite config, safety invariant, prose, and license. We add no
protocol behavior, bounds, or properties.

## References

- [Pinned repository](https://github.com/danwt/demo-chain-replication/tree/fafaf3581629a9675396a4d0a3bca2cb02aa3478)
- [Executable model](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.tla)
- [TLC configuration](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.cfg)
- [Protocol notes](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/README.md)
- [GPL-3.0 license](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/LICENSE)

The importer copied every upstream file byte-for-byte. The prompt only
paraphrases the pinned source and keeps its public names.
