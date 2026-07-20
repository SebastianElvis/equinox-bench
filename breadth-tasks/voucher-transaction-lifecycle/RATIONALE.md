# voucher-transaction-lifecycle

## What it is

Specify the lifecycle of the Voucher Transaction System described in RFC 3506, using the upstream transaction-system model.

## Why it is chosen

It adds a standards-linked transaction lifecycle artifact and broadens the concurrency side beyond classic locks and barriers.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byihive/VoucherLifeCycle.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byihive/README.md)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The operational prompt is grounded in the linked upstream module,
documentation, and RFC. The Observable Interface was mechanically extracted
after import:

- constants: `V`
- variables: `vState, vlcState`
- detected Init/Next/Spec-family definitions: `VInit, VNext, VSpec`
- checker entry points: `SPECIFICATION VSpec`

Package status: `prompt_ready`: the prompt specifies every lifecycle state,
transition, terminal case, and consistency relationship.
