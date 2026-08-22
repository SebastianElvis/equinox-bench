# write-through-cache-refinement

## Summary

Specify a write-through cache between a bus and internal memory. Requests and replies pass through the cache, writes propagate to memory, and the cache implementation must refine the internal-memory specification.

## Why selected

It is a state-rich cache-coherence case study with an explicit implementation/refinement check and a documented faulty read-path mutation.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `not_satisfied` | the current task definition review found that the prompt is not self-contained. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `not_satisfied`: the current task definition review found that the prompt is not self-contained.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the root module, its complete locally resolved TLA+ module
dependency closure, every declared TLC configuration, the prose document, and
the MIT license byte-for-byte. `hidden-eval-data/manifest.yaml` records a SHA-256 digest for
every copied file.

The behavior paragraph in `task-input/prompt.md` is derived only from the linked source
prose. No TLA+ comments or executable expressions were used to author that
paragraph. The Observable Interface was mechanically extracted after import:

- constants: `Send, Reply, InitMemInt, Proc, Adr, Val, QLen`
- variables: `memInt, wmem, ctl, buf, cache, memQ`
- detected Init/Next/Spec-family definitions: `Init, LM_Inner_IInit, LM_Inner_INext, LM_Inner_ISpec, MCInitMemInt, M_IInit, M_INext, M_ISpec, Next, Spec`
- checker entry points: `SPECIFICATION Spec`

Package status: `prompt_ready`: the local source documentation provides enough operational detail for this initial review draft. Hidden behavior tests are not attached.

**References.**

- [source protocol/checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpecifyingSystems/CachingMemory/MCWriteThroughCache.tla)
- [source prose used for the behavior prompt](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SpecifyingSystems/CachingMemory/README)
- [Pinned TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773)
