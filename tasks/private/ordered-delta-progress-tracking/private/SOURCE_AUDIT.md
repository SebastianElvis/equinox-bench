# Source Audit

Primary sources:

- SOSP 2013 paper:
  `docs/related-work/2013-murray-naiad-timely-dataflow-sosp.pdf`
  (SHA-256
  `4d7dbc7a401a90685bf5d92394c25dd7a72d51d9b1121fd7da5e3d7ea0a9fe4a`)
- Formal TLA+ specification, model-checking, and proof report:
  `docs/related-work/2013-rodeheffer-naiad-clock-formal-report.pdf`
  (SHA-256
  `08b7764b659f499dae7a754571f01f43347501b7bf661f0e33bea2c241b5e7cb`)
- Pinned official TLA+ Examples artifact entry:
  `curation/sources/tlaplus-examples/specifications/naiad/README.md`
  at revision `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`
  (SHA-256
  `7a4afe7b1152482f7d4a1215cd7b729c23a04832d50640722ff7a987cd27666d`)

The artifact entry is covered by the repository MIT license, archived as
`docs/related-work/2013-naiad-clock-artifact-MIT.LICENSE.txt` (SHA-256
`9fce60dd2b6c2be72803e96fc67f0a34b91b073ead999cea21d00c33b8bce147`).
Neither
Microsoft-hosted PDF states an open redistribution license; adjacent rights
records require linking rather than republishing them in a public release.

No source title, author, or protocol name appears in the scored prompt. The
oracle is an independently named two-stage finite transcription of the
source's operation, ordered broadcast, receive, accounting, and vacancy-safety
semantics.
