# ckBTC lifecycle

This artifact models the stateful conversion and bookkeeping workflow behind DFINITY's chain-key Bitcoin integration. It was chosen as a production-derived, multi-phase storage/transaction task with substantially different state from consensus protocols.

- Upstream root: [Ck_BTC.tla](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ckbtc/Ck_BTC.tla)
- Upstream project notes: [TLA+ models](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md)
- Immutable source revision: [09151cf](https://github.com/dfinity/formal-models/tree/09151cf5ea555afe62c5055b4188cfc54c7f98bf)
- Imported helper dependency: [Functions.tla](https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ledger-archive/Functions.tla)

The package is `prompt_ready`: its operational reconstruction is grounded in
the pinned implementation model and project notes. Hidden semantic tests are
not yet attached.

The package includes the pinned ledger-archive `Functions.tla` helper because
`Ck_BTC.tla` and its extension modules instantiate it. The file is imported
byte-for-byte from the same immutable DFINITY revision as the executable root.
