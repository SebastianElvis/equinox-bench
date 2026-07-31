# split-waitset-blocking-queue

## Summary

A bounded blocking queue with distinct producer and consumer waiting sets.

## Why selected

The source specification is a separately checked implementation level motivated by a real deadlock fix and refinement mapping.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable behavior contract and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the observable interface is missing, so the bounded execution reached no declared action. |
| `task_definition` | `unknown` | the observable interface is missing. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the observable interface is missing, so the bounded execution reached no declared action.
- `task_definition` is `unknown`: the observable interface is missing.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
source license byte-for-byte. `task.yaml` records a SHA-256 digest
for every copied file.

Package status: `prompt_ready`: the prompt is based on the linked source documentation. The curator copied the observable interface from the imported root and checker configuration.

**References.**

- [source executable root](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueueSplit.tla)
- [source documentation](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/README.md)
- [source documentation](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.swud.md)
- [source documentation](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/.github/notes.md)
- [Pinned source repository](https://github.com/lemmy/BlockingQueue/tree/68715979666344cbcc66fa621b27039f281bdd5c)
