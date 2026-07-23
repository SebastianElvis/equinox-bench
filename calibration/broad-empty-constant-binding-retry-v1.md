# Broad SANY empty-constant binding retry v1

This diagnostic retry covers the three immutable upstream tasks whose audited
config binding previously stopped at `empty constant declaration`:

- `dijkstra-mutex-four-processors`, frozen by
  `registry/declared-surface-broad-empty-constant-unbound-v1.json`;
- `dijkstra-mutual-exclusion`, frozen by
  `registry/declared-surface-broad-empty-constant2-unbound-v1.json`; and
- `ewd687a-diffusing-termination`, frozen by
  `registry/declared-surface-broad-empty-constant3-unbound-v1.json`.

All three frozen inputs record a passing pinned-SANY export preflight for the
upstream `Init` and `Next` operators. Their Toolbox-generated root modules put
`CONSTANTS` on one line and the exact model-value names on the following,
unindented line. Commit `80b78a8` admits that source-valid formatting only when
the conservative declaration parser accounts for the whole continuation.

The audited binding retries now recover the exact model-value declarations and
advance to a different, still fail-closed adapter gap. Each config substitutes
an inherited constant with a generated nullary helper whose definition spans
multiple source lines:

| Task | Exact recovered declarations | Next rejected helper |
|---|---|---|
| `dijkstra-mutex-four-processors` | `p1`, `p2`, `p3`, `p4` | `const_1293897507996435000` |
| `dijkstra-mutual-exclusion` | `p1`, `p2`, `p3` | `const_1293897152927428000` |
| `ewd687a-diffusing-termination` | `L`, `P1`, `P2`, `P3` | `const_1633116534008311000` |

The current binding policy intentionally accepts only single-line exported
operator targets, so no semantic identity execution or gold promotion is
claimed for these tasks. The focused regression test recomputes these outcomes
from the hashed frozen reports and immutable local imports.
