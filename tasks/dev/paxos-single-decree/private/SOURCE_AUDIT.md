# Source audit

The task is derived from the official TLA+ Examples single-decree Paxos
artifact at revision `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.

- [Pinned artifact directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Paxos)
- [Pinned `Paxos.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Paxos/Paxos.tla),
  locally cached at
  `curation/sources/tlaplus-examples/specifications/Paxos/Paxos.tla`
  (SHA-256
  `cda7cef60840dd587f317de41ed25abaaa828f988a51a0b9c502ea6b4e4c0db0`).
- Leslie Lamport, [“Paxos Made Simple”](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf),
  archived as `docs/related-work/2001-lamport-paxos-made-simple.pdf`
  (SHA-256
  `c83b5141257730d6fd20097ef17ebd02a02dfcb1809bad5873b7739659bb3f2b`).
- [Pinned MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md),
  archived as `docs/related-work/tlaplus-examples-47b0e2c.LICENSE`
  (SHA-256
  `9fce60dd2b6c2be72803e96fc67f0a34b91b073ead999cea21d00c33b8bce147`).

The oracle preserves the source artifact's prepare, promise, safe-value,
accept, and quorum semantics. The benchmark adds a finite ballot bound, an
explicit learner action, exact observable record schemas, hidden temporal
checks, and projected trace tests. It does not import MultiPaxos, EPaxos, log,
leader, or reconfiguration behavior.

The public prompt intentionally retains the original protocol name because
this is a development task rather than a contamination-resistant scored task.

Prompt version 1.1 exposes the exact bounded ballot domain, distinguished
absence-value union, and all three record schemas used by the source-derived
oracle. No transition, quorum, safe-value, or fairness semantics were changed
by this contract-only repair. Candidate `Safety` and `Liveness` now have
dedicated evaluator configurations in addition to the independent hidden
properties.
