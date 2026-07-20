# asyncio-lock-cancel-holder-bug

## What it is

The first historical Python asyncio lock model, including cancellation of a lock holder.

## Why it is chosen

It is grounded in a real implementation revision and preserves a documented deadlocking behavior as an intentional semantic target.

## References

- [Upstream executable root](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step1.tla)
- [Upstream documentation](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/README.md)
- [Pinned upstream repository](https://github.com/Alexander-N/tla-specs/tree/e17070a97205ced3b306bfb80268517781578b7c)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `prompt_ready`: the semantic prompt is grounded in the linked upstream prose; its observable-interface block was mechanically transcribed from the imported root and checker configuration.
