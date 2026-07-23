# Broad-surface probes: four adapter gaps and Sailfish timeout

Date: 2026-07-21

Five source-grounded broad-surface probes extend the frozen diagnostic record.
SANY resolves exported `Init`, `Next`, and the state vector for every task, and
the breadth audit identifies each surface as parser-supported with no semantic
contract. Four tasks stop at exact, actionable adapter boundaries:

- `single-lane-bridge-coordination` lacks substitutions for `CarsRight`,
  `CarsLeft`, `Bridge`, and `Positions` in both identity directions.
- `dijkstra-mutual-exclusion` requires the undeclared root-level finite
  operator override `defaultInitValue`.
- `ewd687a-diffusing-termination` lacks substitutions for `Procs`, `Leader`,
  and `Edges` in both identity directions.
- `echo-wave-checker` requires the undeclared root-level finite operator
  override `NoNode`.

`sailfish-dag-consensus-checker` reaches TLC in both directions and exceeds the
60-second bound in each. These are diagnostic infrastructure/timeout outcomes,
not agent scores, so every report retains `official_pass: null`.

The five frozen reports can be reproduced without re-running TLC:

```sh
for report in \
  registry/declared-surface-broad-bridge-unbound-v1.json \
  registry/declared-surface-broad-empty-constant2-unbound-v1.json \
  registry/declared-surface-broad-empty-constant3-unbound-v1.json \
  registry/declared-surface-broad-echo-unbound-v1.json \
  registry/declared-surface-broad-thirteenth1-v1.json
do
  uv run python scripts/run_declared_surface_gold_probe.py \
    --output "$report" --check
done
```
