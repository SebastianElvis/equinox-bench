# split-waitset-blocking-queue

## What it is

A bounded blocking queue with distinct producer and consumer waiting sets.

## Why it is chosen

The upstream model is a separately checked implementation level motivated by a real deadlock fix and refinement mapping.

## References

- [Upstream executable root](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueueSplit.tla)
- [Upstream documentation](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/README.md)
- [Upstream documentation](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/BlockingQueue.swud.md)
- [Upstream documentation](https://github.com/lemmy/BlockingQueue/blob/68715979666344cbcc66fa621b27039f281bdd5c/.github/notes.md)
- [Pinned upstream repository](https://github.com/lemmy/BlockingQueue/tree/68715979666344cbcc66fa621b27039f281bdd5c)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `prompt_ready`: the semantic prompt is grounded in the linked upstream prose; its observable-interface block was mechanically transcribed from the imported root and checker configuration.
