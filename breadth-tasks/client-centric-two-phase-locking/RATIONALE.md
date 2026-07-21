# client-centric-two-phase-locking

## What it is

This model combines two-phase commit with strict two-phase locking. Two
transaction managers exchange votes and global decisions with two resource
managers. The resource histories are checked with a client-centric isolation
model.

## Why it is chosen

The task covers atomic commit, lock-driven serialization, abort-on-timeout,
nondeterministic message handling, fairness, and semantic history checks. The
upstream config checks atomicity and serializability, not only types. It comes
from the artifact for a published formal-methods paper.

## References

- [Pinned repository](https://github.com/cwi-swat/tla-ci/tree/da10d932270879f5e9d21eb3ed192b2d57d99109)
- [Model-checking wrapper](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.tla)
- [Protocol model](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL.tla)
- [TLC configuration](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/ClientCentric2PL_MC.cfg)
- [ASYDE 2020 paper](https://doi.org/10.1007/978-3-030-67220-1_4)
- [BSD-2-Clause license](https://github.com/cwi-swat/tla-ci/blob/da10d932270879f5e9d21eb3ed192b2d57d99109/LICENSE)

## Artifact and prompt derivation

The importer copied the complete local dependency graph, config, README, and
license byte for byte. The prompt follows the generated TLA+ behavior, not the
informal comments where their branch labels differ.
