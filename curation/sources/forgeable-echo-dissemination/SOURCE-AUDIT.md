# Forgeable-identity threshold dissemination source audit

## Primary lineage sources

- Bracha and Toueg, [“Asynchronous Consensus and Broadcast
  Protocols”](https://doi.org/10.1145/4221.214134), *Journal of the ACM*,
  1985.
- [Pinned official TLA+ Byzantine broadcast artifact
  directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz).
- [Pinned TLA+ Examples MIT
  license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE).

The local pinned artifact is
`docs/related-work/2016-tlaplus-examples-bcastByz.MIT.tla`, SHA-256
`c0238947351cce5debb0543f11cde2b0ed7e84fb7b3339651cd0750e639e6a7d`.

## Relationship to the source

This task is a newly authored semantic variant, not a transcription of the
paper or artifact. The parent lineage uses authenticated sender identities in
threshold evidence. This variant changes that assumption at the state-machine
boundary: `ReceiveEcho(receiver, claimed, source)` distinguishes the claimed
identity from the actual source. A correct source may claim only itself after
sending; a faulty source may selectively attach any participant identity.

The scope is deliberately narrow. “Unauthenticated” means that echo identity
claims are forgeable. The task does not model keys, signatures, MACs,
cryptographic compromise, payload substitution, replay across protocol
instances, or a complete unauthenticated transport stack.

## Why selected

Authentication is a high-impact semantic assumption in Byzantine protocols.
An agent that recalls the familiar authenticated threshold-relay template will
reject intended forge traces and may incorrectly retain relay/agreement
liveness. Conversely, an accept-any-message model can fail to separate actual
source from claimed identity, record forged evidence, deduplicate claims, or
apply fairness only to genuine correct-source traffic. All of these errors
have machine-distinguishing evidence.

## Audited semantics

- The initial sender disseminates at most once; a correct sender reaches every
  correct node, while a faulty sender may choose any correct subset.
- Correct nodes echo after initial receipt or `N - 2*T` distinct claims.
- Correct-source receipt requires `source = claimed` and a prior send.
- Faulty-source receipt permits any claimed identity and records it in
  `forged[receiver]`.
- Duplicate claimed identities cannot contribute twice at one receiver.
- Delivery requires `N - T` distinct claims.
- Weak fairness covers correct echoing, genuine correct-to-correct receipt,
  and enabled correct delivery, but not faulty injections.
- Correct-sender validity remains required. Arbitrary-delivery relay is
  intentionally absent because a selective forgery need not reach peers.
- The finite exploration constraint admits at most two forged
  receiver/claim pairs and is not a protocol guard.

## Rights and disposition

The official artifact is MIT licensed. The benchmark prompt and rationale are
new CC BY 4.0 text; the oracle, PlusCal realization, traces, mutants, and
machine evidence are new Apache-2.0 material. The final executable task digest
is `sha256:8b0d9dbd74b2b6c092616224cb0cab414ed4509957f4f47e5ec6436b0aade75d`.
Machine audit is complete; independent Expert B review is not claimed.
