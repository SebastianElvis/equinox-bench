# Authenticated threshold-relay dissemination

## Summary

Nodes relay authenticated statements and deliver a sender's value after
observing threshold evidence. Correct and Byzantine participants are separated
explicitly, and delivery depends on sender behavior and fault bounds.

## Why selected

Byzantine broadcast makes fault and authentication assumptions semantically
visible. Threshold inequalities that differ by one, or an incorrect treatment
of faulty senders, produce plausible executable specifications with materially
different agreement and validity behavior.

## Key semantic discriminators

Only authenticated senders can contribute their own relay identity; evidence
is set-based rather than duplicate-counted; relay and delivery thresholds are
distinct; correct-sender validity differs from faulty-sender behavior; and
agreement/liveness depend on the declared fault bound. The hidden mutants
target each boundary separately.

## Provenance

This artifact-backed task is adapted from an MIT-licensed authenticated
Byzantine broadcast model in the official TLA+ Examples corpus. Its anonymized
prompt, finite scopes, private properties, witnesses, and mutants are
benchmark-specific.

## References

- [Official TLA+ Byzantine broadcast artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz)
