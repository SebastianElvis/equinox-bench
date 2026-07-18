# Worker cycle

## Summary

Independent workers repeatedly move through idle, ready, and done phases. The
task is a deliberately small state-machine formalization exercise with no
communication or shared resource contention.

## Why selected

This is an anchor task for separating basic TLA+ package construction from
protocol reasoning. A capable agent should solve it reliably, so failures
usually indicate syntax, configuration, framing, or temporal-specification
problems rather than benchmark difficulty.

## Key semantic discriminators

The model must preserve the exact phase cycle, expose each parameterized
action, admit concurrent interleavings among workers, and state liveness under
the supplied fairness assumptions. Stutter-only and unreachable-action models
are rejected.

## Provenance

This is a newly authored CC BY 4.0 benchmark fixture with a corresponding
Apache-2.0 oracle implementation. It is not derived from a named research
protocol and is retained only as a development-set calibration anchor.

## References

- [Lamport, Specifying Systems](https://lamport.azurewebsites.net/tla/book.html)
