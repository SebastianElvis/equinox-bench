# Exported configured-specification three-task diagnostic

The first bounded retry of the three smallest exported configured-specification
roots is frozen as a non-authoritative infrastructure diagnostic. It must not
be used for promotion, semantic classification, or benchmark scoring.

All three tasks were classified as `infrastructure_error` before either TLC
refinement direction started:

- `phantom-read-copy-update-memory-safety`
- `snapshot-isolation-key-value-store`
- `lamport-fast-mutual-exclusion`

The adapter correctly found the configured `Spec` and its exported `Init` and
`Next`, but emitted an empty observable-variable vector. Contract validation
therefore rejected each probe. Later adapter work added exact transitive state
resolution, so this failure no longer describes the current implementation.

The companion attestation pins the historical report SHA-256 and its original
frozen-input SHA-256. The input audit has since been regenerated after the
adapter correction; consequently, reproducing this obsolete failure against
current bytes is neither expected nor desirable. Authoritative retries must
use the repaired adapter, exact source-derived state, audited configuration
bindings, and a serialized semantic-probe queue.
