# Hazmat secret-store recovery

## What it is

This upstream model describes crash-safe reconciliation of host-owned and
session-local credential copies across recovery, materialization, runtime
refresh, harvest, cleanup, and repeated launches. It includes divergent-copy
archival and two runtime credential sinks.

## Why it is chosen

The state machine has several interacting phases and recovery paths, a
committed TLC configuration, and implementation-facing comments. It tests
whether an NL-to-TLA+ agent can preserve recovery ordering, conflict handling,
and cross-session isolation rather than implementing only a generic crash bit.

Taxonomy caveat: this is application credential recovery, not a
persistent-memory concurrency algorithm. It is a provisional breadth
substitute.

## References

- [Pinned upstream root](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/MC_SecretStoreRecovery.tla)
- [Pinned upstream configuration](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/MC_SecretStoreRecovery.cfg)
- [Pinned TLA+ documentation](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/tla/README.md)
- [Pinned MIT license](https://github.com/dredozubov/hazmat/blob/34e57a3e5ab3edad462a70b191c5032832c2d206/LICENSE)
