# Next semantic binding pool v1

This audit classifies all 94 scored tasks that still lack semantic contracts without writing any
TLA+ behavior. It uses only immutable upstream roots, imported configurations, exact operator
parsing, and committed probe history. The machine-readable record is
`registry/next-semantic-binding-audit.yaml`.

## Main finding

The fastest untouched pool contains 12 tasks. Each already has textual root-level `Init` and
`Next`, at least one imported upstream configuration, and config bindings accepted by the audited
source-grounded adapter. They were skipped because their prompt-to-declared-surface classification
is partial, empty, or absent. The next milestone should align those prompts' observable APIs and
then run identity probes in the frozen source-size order. No transition relation needs to be
authored.

The remaining exact high-confidence roots are not an untouched easy pool: they have already been
probed and are dominated by TLC timeouts or known infrastructure errors. Retrying them unchanged
would not grow semantic coverage quickly. A retry should use a smaller configuration only when that
configuration already exists in the pinned upstream artifact.

## Deterministic order

1. Align prompts and probe the 12 untouched exact direct roots.
2. Apply the existing SANY exported-operator preflight to unattempted wrapper roots in increasing
   source-size order, retaining only uniquely resolved `Init`, `Next`, and state declarations.
3. Group config failures by their exact audited diagnostic and implement only generic,
   source-evidenced adapters.
4. Revisit exact timeout cases only after locating smaller upstream configurations.

The generated report records every task ID, domain, benchmark category, source size, adapter group,
exact diagnostic, and committed prior probe outcome. It also gives per-batch domain and category
counts so quota drift is visible before execution.
