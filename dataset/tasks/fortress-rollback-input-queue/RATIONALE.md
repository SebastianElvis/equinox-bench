# fortress-rollback-input-queue

## What it is

This is the executable model of Fortress Rollback's circular input queue. It
covers insertion, predictions, rollback tracking, requested-frame protection,
discard, runtime delay, wraparound, and deterministic freezing after peer
removal.

## Why it is chosen

The task comes from a production concurrency project and maps to its Rust
implementation. Its freeze behavior is more complex than a normal bounded
queue: peer-removal paths must converge on an agreed input, while missing
frames fail safely. Upstream provides the config, behavioral safety invariant,
detailed docs, and license. We add no behavior, bounds, or invariants.

## References

- [Pinned repository](https://github.com/wallstop/fortress-rollback/tree/224f325bb22405c59c4826d1fb276d77b39d5429)
- [Executable model](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/InputQueue.tla)
- [TLC configuration](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/InputQueue.cfg)
- [Model documentation](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/specs/tla/README.md)
- [Production architecture](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/docs/architecture.md)
- [Specification mapping](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/docs/specs/spec-divergences.md)
- [MIT license](https://github.com/wallstop/fortress-rollback/blob/224f325bb22405c59c4826d1fb276d77b39d5429/LICENSE-MIT)

## Artifact and prompt derivation

The importer copied the root, config, three documents, and license
byte-for-byte. The manifest records every path and SHA-256 digest. The prompt
paraphrases only pinned materials and keeps exact public names.
