# One-step crash consensus

## What it is

This task models the one-step part of a binary consensus algorithm. Processes
propose zero or one, collect abstract vote counts, and either decide a value or
fall back to the underlying consensus algorithm. A bounded number of processes
may fail before proposing.

## Why it is chosen

The model combines a strict resilience threshold, failure accounting,
asynchronous receipt, weak fairness, and temporal one-step guarantees. The
official finite TLC configuration already checks its type invariant and both
temporal properties. This makes the artifact useful without inventing a new
transition system or checker configuration.

## References

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.tla)
- [Immutable upstream TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/cf1s_folklore.cfg)
- [Immutable upstream documentation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/cf1s-folklore/README.md)
- [Original DSN 2006 paper](https://doi.org/10.1109/DSN.2006.47)
- [Pinned upstream repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt status

The breadth importer copied the executable root, the upstream TLC
configuration, the upstream documentation, and the MIT license byte-for-byte.
`breadth-task.yaml` records the immutable commit and SHA-256 digest of every
copied file. `PROMPT.md` describes the source model in natural language and
keeps the source operator and variable names needed by the observable API.
The pinned source has unusual `Faulty` counter behavior in its `V1` branch;
the prompt states that behavior instead of repairing it.
