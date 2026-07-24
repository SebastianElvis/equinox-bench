# KayaDB WAL crash recovery

## What it is

This upstream model captures a bounded write-ahead log, volatile appends,
fsync-and-ack, crash, and reconstruction of the durable prefix. Its central
contract is that every acknowledged record appears in the recovered prefix.

## Why it is chosen

The model is compact but executable and directly tied to a storage
implementation. It provides a useful anchor task for distinguishing
acknowledged durability from merely appended state and for checking that a
candidate models volatile loss at crash.

Taxonomy caveat: this is single-node storage WAL recovery rather than a
shared-memory recoverable data structure. The source is provisional because an
unrelated later repository commit credits Claude, although the model file
itself is human-attributed.

## References

- [Pinned upstream root](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/spec/specs/wal/WalCrash.tla)
- [Pinned upstream configuration](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/spec/specs/wal/WalCrash.cfg)
- [Pinned project documentation](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/README.md)
- [Pinned Apache-2.0 license](https://github.com/Tuntii/KayaDB/blob/4fcf14761e803a53223f40a36ac131dce831cb9c/LICENSE-APACHE)
