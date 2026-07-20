# Forgeable-identity threshold dissemination

## Summary

Nodes relay unauthenticated identity claims and deliver after threshold
evidence. A Byzantine source can forge any participant's claim selectively.

## Why selected

This genuine semantic variant tests whether an agent turns the prose
authentication change into a different state machine instead of recalling a
familiar reliable-broadcast template. It intentionally loses relay/agreement
for adversarially caused delivery while retaining correct-sender validity
under fair correct communication.

## Key semantic discriminators

A correct source can claim only itself; a faulty source can claim any node;
the model records forged claims; duplicate claims do not count twice; relay
and delivery thresholds remain distinct; and fairness applies only to genuine
correct-source traffic. Hidden evidence targets each boundary.

## Provenance

This expert-authored semantic variant is derived from the MIT-licensed
authenticated Byzantine broadcast model in the official TLA+ Examples corpus.
The forgeable channel semantics, oracle, prompt, finite scopes, properties,
witnesses, and mutants are newly authored for this benchmark.

## References

- [Official TLA+ Byzantine broadcast artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz)
- [Bracha and Toueg, *Asynchronous Consensus and Broadcast Protocols*](https://doi.org/10.1145/4221.214134)
