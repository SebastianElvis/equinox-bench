# Deterministic bounded projected-trace bases

`scripts/extract_projected_trace_basis.py` extracts positive traces from a
committed, promoted upstream oracle without writing protocol transitions or
hand-authoring witnesses.

The extractor requires a committed semantic contract, byte-exact
`semantic-small.cfg`, and a mechanically generated finite-evaluation dossier.
It invokes TLA+ Tools 1.7.4 inside the pinned semantic Docker image with the
network disabled, one TLC worker, a fixed seed and fingerprint polynomial, and
the repository's host-wide semantic-sidecar lock.

## Projection semantics

TLC first exhausts the complete source state graph. The extractor verifies a
zero exit code, `0 states left on queue`, a complete-search depth, a DOT node
count equal to TLC's distinct-state count, and configured size/time limits.
Timeout, incomplete output, a truncated graph, or inconsistent counts fails
closed.

Only after full exploration are states mapped to the variables declared by the
semantic contract. Raw states with the same observable values are merged, and
their outgoing transitions are unioned. Thus auxiliary source state is treated
existentially. The extractor deliberately does not use TLC `VIEW` during
exploration, because collapsing fingerprints before successor generation can
discard behavior belonging to another auxiliary-state representative.

Every output contains:

- canonical projected states and stable content-derived identifiers;
- projected edges and TLC's source action labels;
- deterministic breadth-first positive traces through the raw graph, rendered
  over projected state identifiers;
- exact source-module, manifest, semantic-contract, finite-config, dossier,
  Docker-image, and TLA+ Tools hashes;
- deterministic seed, worker, fingerprint, timeout, state, graph-size, trace,
  and depth settings; and
- explicit `diagnostic_only: true`, `official_pass: null`, and no unbounded
  completeness claim.

Version 1 fails closed for nullary operator overrides and config model-value
substitutions whose wrapper binding cannot yet be reproduced without renaming.
This is an explicit adapter boundary, not a semantic failure.

## Demonstration

The frozen demonstration uses the promoted upstream
`auxiliary-variable-lock` task. TLC exhausts 12 raw states from 21 generated
states at depth 5. The reachable cyclic graph permits 20 deterministic positive
traces under the configured depth bound, so all 20 are emitted without manual
trace selection.

Reproduce it with:

```text
uv run python scripts/extract_projected_trace_basis.py \
  auxiliary-variable-lock \
  --output trace-bases/auxiliary-variable-lock-small-v1.json \
  --trace-count 20 \
  --max-depth 12 \
  --max-states 100 \
  --timeout-seconds 120
```
