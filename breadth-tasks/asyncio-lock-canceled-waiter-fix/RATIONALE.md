# asyncio-lock-canceled-waiter-fix

## What it is

The fixed asyncio lock model that permits acquisition past canceled waiters.

## Why it is chosen

It is the upstream semantic fix paired with a linked Python implementation patch, giving the benchmark a genuine bug/fix distinction.

## References

- [Upstream executable root](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/step3.tla)
- [Upstream documentation](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/asyncio-lock/README.md)
- [Pinned upstream repository](https://github.com/Alexander-N/tla-specs/tree/e17070a97205ced3b306bfb80268517781578b7c)

## Artifact and prompt derivation

The importer copied the executable root, its complete locally resolved TLA+
dependency closure, every declared checker configuration and document, and the
upstream license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest
for every copied file.

Package status: `prompt_ready`: the semantic prompt is grounded in the linked upstream prose; its observable-interface block was mechanically transcribed from the imported root and checker configuration.
