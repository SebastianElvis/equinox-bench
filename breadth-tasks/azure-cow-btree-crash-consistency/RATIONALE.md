# Azure CoW B+tree crash consistency

## What it is

This upstream Microsoft/Azure model specifies crash consistency for a
copy-on-write B+tree metadata layer without a WAL or fsync. It models dual
metadata pages, checksummed leaves, inflight writes, independently clean,
torn, or dropped writes, reboot recovery, and leaf-scan rebuilding.

## Why it is chosen

It is the strongest fit in this batch for persistent/recoverable concurrency:
the task requires exact reasoning about partial persistence and recovery from
torn writes, not just process restart. Its committed configuration exhausts a
nontrivial state space while remaining practical for early evaluation.

Taxonomy caveat: this is crash-consistent storage-engine metadata rather than a
canonical recoverable lock-free object.

## References

- [Pinned upstream root](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.tla)
- [Pinned upstream configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.cfg)
- [Pinned storage documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
