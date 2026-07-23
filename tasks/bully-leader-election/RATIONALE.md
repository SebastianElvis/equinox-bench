# bully-leader-election

## What it is

This is a PlusCal model of the Bully election algorithm. The old highest-ID
leader is failed, more peers may also be failed, and a live initiator starts an
election through election, OK, and leader messages.

## Why it is chosen

The model combines failures, ordered identities, message handling, timeout
abstraction, weak fairness, and a real liveness property. Its exact five-peer
config finishes inside the source-screening limit. The task adds a useful
election family without changing the upstream model.

## References

- [Pinned repository](https://github.com/polikow/bully_election/tree/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44)
- [PlusCal and TLA+ model](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.tla)
- [TLC configuration](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.cfg)
- [Protocol report](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.pdf)
- [MIT license](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/LICENSE)

## Artifact and prompt derivation

The importer copied the model, config, report, and license byte for byte. The
prompt preserves the exact source state, actions, fairness, and property.
