# mvcc-transaction-termination

## What it is

This is a multi-version concurrency-control model with snapshot visibility,
logical transaction identifiers, active and committed write conflicts,
dependency-cycle detection, and abort or commit completion.

## Why it is chosen

The task requires an agent to combine transaction lifecycle, version choice,
conflicts, deadlock detection, and temporal fairness. The upstream config
checks a real termination property over three transactions. The model and its
explanatory article series are independently maintained and MIT licensed.

## References

- [Pinned repository](https://github.com/lorin/snapshot-isolation-tla/tree/5a6cd3d3b72f063784f8847731e28f291208231e)
- [MVCC model](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MVCC.tla)
- [Model-checking wrapper](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.tla)
- [TLC configuration](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/MCMVCC.cfg)
- [Design articles](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/README.md)
- [MIT license](https://github.com/lorin/snapshot-isolation-tla/blob/5a6cd3d3b72f063784f8847731e28f291208231e/LICENSE)

## Artifact and prompt derivation

The importer copied the root, dependencies, config, README, and license byte
for byte. The prompt preserves the exact source state, conflict rules,
fairness, and configured liveness property.
