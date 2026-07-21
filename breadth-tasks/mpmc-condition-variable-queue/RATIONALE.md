# mpmc-condition-variable-queue

## What it is

This is a bounded multi-producer, multi-consumer FIFO queue. It models full
and empty blocking through a shared wait set and one-thread notification after
a successful operation.

## Why it is chosen

The model is small, executable, and useful as an anchor task. It requires an
agent to model both queue state and condition-variable style coordination. The
upstream config checks progress availability and buffer bounds. We add no
transition, property, or finite bound.

## References

- [Pinned repository](https://github.com/nikolskiy/learn-tla/tree/d0ae80af8ed900fa3fb10fab35b401383d605e93)
- [Executable model](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/tlaplus/09-mpmc-queue-v2-solution/queue.tla)
- [TLC configuration](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/tlaplus/09-mpmc-queue-v2-solution/queue.cfg)
- [Queue documentation](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/mpmc-queue/README.md)
- [MIT license](https://github.com/nikolskiy/learn-tla/blob/d0ae80af8ed900fa3fb10fab35b401383d605e93/LICENSE)

## Artifact and prompt derivation

The importer copied the root, config, documentation, and license byte for
byte. The prompt is a prose restatement of those pinned files.
