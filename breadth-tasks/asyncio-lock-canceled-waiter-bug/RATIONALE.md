# asyncio-lock-canceled-waiter-bug

## What it is

The historical asyncio lock model in which cancellation is restricted to waiting tasks.

## Why it is chosen

It isolates a second real deadlock: canceled tasks remain in the queue and prevent a runnable task from acquiring an unlocked lock.

## References

- [Upstream executable root](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step2.tla)
- [Upstream documentation](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/README.md)
- [Pinned upstream repository](https://github.com/Alexander-N/tla-specs/tree/e17070a97205ced3b306bfb80268517781578b7c)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `prompt_ready`: the semantic prompt is grounded in the linked upstream prose; its observable-interface block was mechanically transcribed from the imported root and checker configuration.
