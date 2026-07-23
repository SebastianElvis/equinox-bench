# Broad SANY finite-helper binding retry v2

This retry applies the conservative finite-helper recovery to the same three
immutable, SANY-export-verified tasks frozen in the v1 diagnostic. The adapter
accepts only a unique outer nullary definition with a balanced identifier,
finite-set, or tuple-literal body; it does not admit `LET`, `CHOOSE`,
`INSTANCE`, parameterized, local, or ambiguous definitions.

| Task | Verdict | Generated / distinct states | Depth |
|---|---|---:|---:|
| `dijkstra-mutex-four-processors` | timeout | — | — |
| `dijkstra-mutual-exclusion` | pass | 373,692 / 90,882 in both directions | 54 |
| `ewd687a-diffusing-termination` | timeout | — | — |

Each timeout is a two-direction 60-second semantic-probe timeout and therefore
does not claim equivalence. The passing Dijkstra mutual-exclusion task admits
the exact upstream `Proc <- const_1293897152927428000` substitution and reaches
identical bounded state counts in both containment directions. All results are
diagnostic (`official_pass: null`) until normal gold promotion.
