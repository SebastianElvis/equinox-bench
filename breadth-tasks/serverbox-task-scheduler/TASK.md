# Serverbox role-switching task scheduler

## What this task is

This task asks an agent to reconstruct a multi-threaded task scheduler. Worker
threads share one movable scheduler role, while user threads post, wake, and
signal tasks. The model includes front, waiting, and ready queues.

## Why it was chosen

- It models a production scheduler rather than a teaching algorithm.
- The MIT-licensed upstream source has detailed operational comments and an
  exact finite config.
- Atomic signal delivery, deadline wakeup, and movable role ownership create
  several interacting concurrent subprotocols.
- The safety property catches a task appearing in two executable places.
- The unchanged run has a useful medium-sized state space.

The task is source-ready but not semantically calibrated. The configured
liveness result remains diagnostic because the upstream config uses symmetry.

## References

- [Pinned repository](https://github.com/Gerold103/serverbox/tree/1845eb09c528f131e25b7c250ef5d390a2078701)
- [TaskScheduler.tla](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/TaskScheduler.tla)
- [TaskScheduler.cfg](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/tla/TaskScheduler.cfg)
- [Production scheduler README](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/src/mg/sch/README.md)
- [MIT license](https://github.com/Gerold103/serverbox/blob/1845eb09c528f131e25b7c250ef5d390a2078701/LICENSE)
