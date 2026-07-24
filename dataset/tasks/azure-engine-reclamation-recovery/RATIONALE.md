# Azure engine reclamation and crash recovery

## What it is

This upstream Microsoft/Azure model specifies the lifecycle of storage-engine
data pages under concurrent readers, overwrites, eviction, deferred
reclamation, write failure, and crash recovery. Readers pin pages before
publication; retired pages remain unavailable to the allocator until the last
pin is released. Because the allocator bitmap is ephemeral, recovery rebuilds
it by traversing the persistent B-tree root.

## Why it is chosen

The model combines two benchmark-relevant obligations that are often assessed
separately: safe concurrent reclamation and reconstruction of volatile
allocator metadata after a crash. Its upstream TLC configuration is executable,
and its invariants cover use-after-free, double allocation, commit-before-free,
failed-write isolation, and recovery soundness.

This is a storage-engine page lifecycle rather than a canonical recoverable
lock-free object. It nevertheless fits the persistent/recoverable concurrency
category because reclamation safety depends on the interaction between
concurrent readers, allocator reuse, committed persistent roots, and crash-time
reconstruction.

## References

- [Pinned upstream specification](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/engine-reclamation/EngineReclamation.tla)
- [Pinned upstream TLC configuration](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/models/engine-reclamation/EngineReclamation.cfg)
- [Pinned storage-engine documentation](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/cmd/unbounded-storage/README.md)
- [Pinned repository revision](https://github.com/Azure/unbounded/tree/158bc99c9084edfb9135fc25375a623c2e46e00b)
- [Pinned MIT license](https://github.com/Azure/unbounded/blob/158bc99c9084edfb9135fc25375a623c2e46e00b/LICENSE)
