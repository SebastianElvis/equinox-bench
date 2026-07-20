# simplified-fast-paxos

## What it is

Specify Fast Paxos under a model that permits process crashes and lost or duplicated messages. The protocol must preserve nontriviality and consistency while representing the fast-path consensus behavior.

## Why it is chosen

It adds a distinct Paxos-family quorum protocol with explicit crash and unreliable-delivery assumptions and upstream TLC properties.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/FastPaxos.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SimplifiedFastPaxos/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `FastQuorums, FastBallots, any, none, Replicas, Values, Ballots, Quorums`
- variables: `cValue, messages, decision, maxBallot, maxVBallot, maxValue`
- detected Init/Next/Spec-family definitions: `FastInit, FastNext, FastSpec, PaxosInit, PaxosNext, PaxosSpec`
- checker entry points: `SPECIFICATION FastSpec`

Package status: `imported`: the byte-preserving artifact is validated, but the local upstream prose is too terse for a complete operational NL task. `prompt.md` is only a source-grounded draft and must be enriched from the linked paper or project documentation before promotion.
