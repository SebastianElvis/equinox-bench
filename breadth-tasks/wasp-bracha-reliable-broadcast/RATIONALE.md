# Wasp Bracha reliable broadcast

## What it is

This task models Bracha-style asynchronous reliable broadcast with a value
predicate. Correct nodes move through PROPOSE, ECHO, READY, and output steps.
Faulty nodes may fabricate any message at initialization.

## Why it is chosen

It is a compact but semantically rich Byzantine task. It combines four quorum
thresholds, arbitrary faulty messages, monotone predicates, weak fairness,
agreement, validity, totality, and message-integrity checks. The upstream
finite configuration checks all of these properties with one Byzantine node.

The model comes from a production distributed-system repository, has an
Apache-2.0 license, and includes detailed protocol pseudocode and paper links.
No benchmark-authored protocol behavior or finite bound is needed.

## References

- [Immutable executable root](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/rbc/bracha/BrachaRBC.tla)
- [Immutable TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/rbc/bracha/BrachaRBC_N4F1.cfg)
- [Pinned repository](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3)
- [Apache-2.0 license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE)
- [Bracha 1987 paper](https://doi.org/10.1016/0890-5401(87)90054-X)
- [Das, Xiang, and Ren 2021 paper](https://doi.org/10.1145/3460120.3484808)

## Artifact and prompt status

The importer copied the executable model, exact TLC configuration, repository
documentation, and license byte-for-byte. `breadth-task.yaml` records a hash
for every copied file. `PROMPT.md` preserves the source state, actions,
Byzantine abstraction, fairness, and configured properties.
