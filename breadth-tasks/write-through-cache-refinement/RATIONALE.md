# write-through-cache-refinement

## What it is

Specify a write-through cache between a bus and internal memory. Requests and replies pass through the cache, writes propagate to memory, and the cache implementation must refine the internal-memory specification.

## Why it is chosen

It is a state-rich cache-coherence case study with an explicit implementation/refinement check and a documented faulty read-path mutation.

## References

- [Upstream protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpecifyingSystems/CachingMemory/MCWriteThroughCache.tla)
- [Upstream prose used for the semantic prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpecifyingSystems/CachingMemory/README)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)

## Artifact and prompt derivation

The importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `breadth-task.yaml` records a SHA-256 digest for
every copied file.

The semantic paragraph in `prompt.md` is derived only from the linked upstream
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Send, Reply, InitMemInt, Proc, Adr, Val, QLen`
- variables: `memInt, wmem, ctl, buf, cache, memQ`
- detected Init/Next/Spec-family definitions: `Init, LM_Inner_IInit, LM_Inner_INext, LM_Inner_ISpec, MCInitMemInt, M_IInit, M_INext, M_ISpec, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `prompt_ready`: the local upstream prose provides enough operational detail for this breadth-pass draft. Hidden semantic tests are not attached.
