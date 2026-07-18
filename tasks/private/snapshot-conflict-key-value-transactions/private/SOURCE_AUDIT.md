# Source Audit

The primary PODC paper is archived as
`docs/related-work/2017-crooks-client-centric-database-isolation-podc.pdf`.
Its canonical DOI is `10.1145/3087801.3087802`.
The PDF SHA-256 is
`051309743b6ef59d97fc7e03da2171f421626e91328e31626e0a813c70047848`.
No open redistribution license was identified on the author-hosted PDF, so
the adjacent rights record requires linking rather than republishing it in a
public release.

The executable source is the `KeyValueStore` directory of the official TLA+
Examples corpus at pinned local revision
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. The repository is MIT licensed;
the included `ClientCentric.tla` additionally carries a BSD-2-Clause license.
The local source files used for semantic auditing are:

- `curation/sources/tlaplus-examples/specifications/KeyValueStore/KeyValueStore.tla`
- `curation/sources/tlaplus-examples/specifications/KeyValueStore/KVsnap.tla`
- `curation/sources/tlaplus-examples/specifications/KeyValueStore/ClientCentric.tla`
- `curation/sources/tlaplus-examples/specifications/KeyValueStore/LICENSE`

Archived redistribution texts:

- `docs/related-work/2017-crooks-client-centric-database-isolation-podc.LICENSE.txt`
- `docs/related-work/2017-snapshot-conflict-key-value-transactions-artifact-MIT.LICENSE.txt`
  (SHA-256
  `9fce60dd2b6c2be72803e96fc67f0a34b91b073ead999cea21d00c33b8bce147`)
- `docs/related-work/2017-snapshot-conflict-key-value-transactions-clientcentric-BSD-2-Clause.LICENSE.txt`
  (SHA-256
  `e404b1d75682f687e8300aec9ff37ec5a032b0baf370cd5503c8a39e5121acad`)

No source module is copied into the scored prompt. The oracle is a bounded,
independently named operational transcription of the cited artifact.
