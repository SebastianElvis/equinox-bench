# Ring credit termination detection

## Summary

Workers exchange application messages while a colored control token circulates
around a logical ring, accumulating sent-minus-received credit and detecting
global termination only after a clean passive round.

## Why selected

Termination detection combines local activity, messages in flight, conserved
credit, token epochs, and a global liveness conclusion. It is an expert
distributed-systems task whose subtlety comes from the relationship among
subprotocols rather than from a large state schema alone.

## Key semantic discriminators

Sends and receives update opposite sides of credit; backward activity colors
the relevant worker; passive workers contribute state exactly once per token
visit; an inconclusive round resets correctly; and detection requires zero
aggregate credit, a white token, and global passivity. Simplified empty-channel
or all-passive tests are unsound.

## Provenance

The task is adapted from the MIT-licensed official TLA+ EWD998/Safra example.
Its structured prose, anonymized observable API, finite configurations, hidden
traces, fairness cases, and retained mutants are benchmark-specific curation.

## References

- [Official TLA+ EWD998 artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998)
