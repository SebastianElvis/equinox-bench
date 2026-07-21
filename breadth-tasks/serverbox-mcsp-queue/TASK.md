# Serverbox blocked MCSP queue

## What this task is

This task asks an agent to reconstruct a one-producer, many-consumer queue.
The queue uses bounded lock-free blocks and a mutex only for rare block-list
changes. It includes batched publication and competing consumer reads.

## Why it was chosen

- It is a real concurrent queue used by the Serverbox task scheduler.
- The MIT-licensed upstream artifact includes an exact finite config and
  detailed operational comments.
- Its configured safety checks cover block indexes, visible storage, queue
  counts, and mutex ownership.
- Its split publication and consumer claim phases create subtle interleavings.
- The exact safety run is small enough for repeated evaluation.

The task is source-ready but not semantically calibrated. The configured
liveness result remains diagnostic because the upstream config uses symmetry.

## References

- [Pinned repository](https://github.com/Gerold103/serverbox/tree/1845eb09c528f131e25b7c250ef5d390a2078701)
- [MCSPQueue.tla](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/MCSPQueue.tla)
- [MCSPQueue.cfg](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/MCSPQueue.cfg)
- [Production scheduler README](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/src/mg/sch/README.md)
- [MIT license](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/LICENSE)
