# multiple-consumer-single-producer-queue

## What it is

The multiple-consumer, single-producer queue used by Ubisoft's production task scheduler.

## Why it is chosen

It contributes a production-owned queue transition system with an exact upstream TLC configuration.

## References

- [Upstream executable root](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/MCSPQueue.tla)
- [Upstream documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/tla/README.md)
- [Upstream documentation](https://github.com/ubisoft/task-scheduler/blob/77e74e7b3e3c783d9c47955deadf158fcc183f39/README.md)
- [Pinned upstream repository](https://github.com/ubisoft/task-scheduler/tree/77e74e7b3e3c783d9c47955deadf158fcc183f39)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `imported`: the upstream artifact is preserved and validated, but the declared prose does not yet provide a sufficiently complete operational description for an NL-to-TLA+ prompt.
