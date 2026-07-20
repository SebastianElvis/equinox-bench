# unreliable-failure-detector

## What it is

Specify an unreliable failure detector in a clean-crash computation model following the Chandra-Toueg lineage. Preserve strong completeness and eventual strong accuracy.

## Why it is chosen

It directly exercises crash detection and eventual timing-sensitive accuracy, adding liveness-flavored assumptions that differ from agreement and broadcast.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/EnvironmentController.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/detector_chan96/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The operational prompt is grounded in the linked upstream modules and
documentation. The Observable Interface was mechanically extracted after
import:

- constants: `Messages, Boxes, Proc, d0, SendPoint, PredictPoint, N, T, DELTA, PHI`
- variables: `inTransit, inDelivery, suspected, delta, fromLastHeard, localClock, outgoingMessages, procPause, moved, failed, F`
- detected Init/Next/Spec-family definitions: `Init, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `prompt_ready`: the byte-preserving artifact is validated and
the prompt now states the timing model, process schedule, heartbeat behavior,
adaptive suspicion rule, and required temporal properties.
