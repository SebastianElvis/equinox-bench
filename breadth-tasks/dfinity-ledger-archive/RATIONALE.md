# Ledger archiving

This artifact models transfer of ledger history into archive nodes while preserving bookkeeping invariants. It was chosen as an industrial storage protocol with asynchronous multi-component behavior rather than another leader-election variant.

- Upstream root: [Ledger.tla](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ledger-archive/Ledger.tla)
- Upstream project notes: [TLA+ models](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md)
- Immutable source revision: [09151cf](https://github.com/dfinity/formal-models/tree/09151cf5ea555afe62c5055b4188cfc54c7f98bf)

The imported executable closure includes the repository's own
[`Functions.tla`](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ledger-archive/Functions.tla)
at that same immutable revision. Its byte-level SHA-256 digest is recorded in
`breadth-task.yaml` alongside the other ledger-archive modules.

The package is `prompt_ready`: its operational reconstruction is grounded in
the pinned implementation model and project notes. Hidden semantic tests are
not yet attached.
