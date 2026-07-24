# aiorwlock reader-writer lock: source and rights audit

## Primary source

- Repository: <https://github.com/aio-libs/aiorwlock>.
- Pinned commit: `62c1978c406fba5517b26f1b12d346b7579104c4`.
- Executable root: `spec/aiorwlock.tla`.
- Declared configuration: `spec/aiorwlock.cfg`.
- Project documentation: `README.rst`.
- License: Apache-2.0. The upstream `LICENSE` file was copied byte for byte.

## Imported files and hashes

The intake importer copied every file below from the pinned commit. Each
hash is a SHA-256 digest of the file content.

| Role     | Upstream path        | SHA-256 |
|----------|-----------------------|---------|
| root     | `spec/aiorwlock.tla`  | `2f0e22ca1fae9428bee8395fae743844ee759938bc26332de64b2d776d942b83` |
| config   | `spec/aiorwlock.cfg`  | `648a758f3e5959e10b1694c5cec73d9de9d973baadbf97ef68d89d626e585633` |
| document | `README.rst`          | `096fc26b2d066e4b2e56b047c3c58c7231a0a0b8133baa53ae713c4bad047763` |
| license  | `LICENSE`             | `fa99ee9d7727194a9f8994c67d1948dc42e8e00ab809fd4a47acfae119d11403` |

## Semantic audit

The specification models an asynchronous reader-writer lock over a finite,
nonempty set of tasks. Any number of tasks may hold a read lock at once.
Only one task may hold a write lock at a time. A task already holding write
may add a read hold, entering a combined write-then-read state; releasing
from that combined state falls back to the other single mode.

This task keeps the upstream spelling `RAquire` and `WAquire`, and the
upstream invariant name `TypeOK`. The upstream `LockInv` invariant is not
yet mapped to the benchmark's canonical `Safety` operator name; that mapping
is curation work still to do before this task reaches `draft`.

## Rights

The repository is Apache-2.0 licensed. The pinned specification, README, and
license file are archived locally under `dataset/tasks/
aiorwlock-current-production/upstream/` and, as the frozen oracle, under
`dataset/tasks/aiorwlock-current-production/private/oracle/Solution.tla`. The
benchmark's prompt and rationale are newly authored and do not reproduce
`README.rst` prose verbatim.

## Disposition

Entered the intake pipeline with curator status `prompt_ready`: a public
prompt and one finite configuration exist, but hidden traces, mutants, and a
private check suite do not yet exist. See `RATIONALE.md` in the task package
for the remaining curation work.
