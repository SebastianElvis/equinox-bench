# aiorwlock-current-production

## What it is

The read/write lock model maintained in the production aiorwlock repository.

## Why it is chosen

It connects the benchmark to a deployed asyncio library and combines shared reader admission, exclusive writers, and write-to-read ownership transitions.

## References

- [Upstream executable root](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/spec/aiorwlock.tla)
- [Upstream documentation](https://github.com/aio-libs/aiorwlock/blob/62c1978c406fba5517b26f1b12d346b7579104c4/README.rst)
- [Pinned upstream repository](https://github.com/aio-libs/aiorwlock/tree/62c1978c406fba5517b26f1b12d346b7579104c4)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `imported`: the production README explains the lock's public
reader/writer contract, but it does not fully describe the executable model's
task lifecycle and nested ownership transitions. A complete NL task therefore
requires additional upstream prose before promotion.
