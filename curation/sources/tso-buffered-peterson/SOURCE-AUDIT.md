# TSO-buffered Peterson: source and rights audit

## Primary sources

- Peter Sewell et al., [“x86-TSO: A Rigorous and Usable Programmer's
  Model”](https://www.cl.cam.ac.uk/~pes20/weakmemory/cacm.pdf),
  *Communications of the ACM*, 2010.
- Herdtools7, [pinned x86 litmus
  catalogue](https://github.com/herd/herdtools7/tree/d7aeb2e97b410e15029133bc37ce287b7068ca89/catalogue/x86),
  revision `d7aeb2e97b410e15029133bc37ce287b7068ca89`.
- TLA+ Examples, [pinned Peterson
  specification](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Peterson.tla),
  revision `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.

The x86-TSO paper explicitly describes FIFO store buffers, store/load
relaxation, and MFENCE as flushing the local buffer. The pinned Herdtools7
license states that Herdtools7 and its catalogue are CeCILL-B except for listed
exceptions; the x86 catalogue is not listed as an exception.

## Relationship to the sources

This is a newly authored bounded composition, not a transcription of any one
source. The official Peterson model supplies the lock lineage under
sequentially consistent interleaving. The x86-TSO paper and Herdtools catalogue
supply the weak-memory lineage. The benchmark makes store buffers, oldest-first
flush, a drained full fence, and saved post-fence loads explicit TLA+ state.

The model intentionally covers only two shared intent locations, one victim
location, Boolean intent stores, and bounded acquisition rounds. It does not
claim to formalize the complete x86 instruction set, cache hierarchy,
same-location load forwarding, locked operations, compiler transformations,
or every Herdtools execution relation. Because this protocol performs its
loads after a drained fence, the supplied task-specific TSO module needs only
the write-record and FIFO-flush fragment.

## Why selected

This task separates weak-memory formalization from ordinary interleaving.
Agents must represent delayed visibility, per-core FIFO ordering, a non-vacuous
full fence, strong flush fairness, and a release that may remain buffered while
the next bounded acquisition begins. Plausible shortcuts—immediate stores,
LIFO flush, bypassed fence, stale loads, or an immediate release—are often
invisible in a sequentially consistent Peterson model but have short,
machine-checkable witnesses here.

## Semantic audit

- `Thread` has exactly two members and `None` is distinct from both.
- Intent and victim stores append to only the issuer's buffer.
- `Flush(p)` applies and removes exactly the oldest local record.
- A fence passes only after the issuing thread's complete buffer drains.
- Intent loads read the other thread's shared flag; victim loads read the
  shared victim register.
- Saved loads remain stable until explicitly refreshed.
- Entry uses both snapshots: the other intent is false or the issuer is not
  the saved victim.
- Exit appends a false intent store instead of immediately clearing memory.
- Three records are possible only through buffered release followed by the
  next round's true-intent and victim stores.
- Program progress is weakly fair; nonempty-buffer flushing is strongly fair.

## Rights

Herdtools7 is used as a cited and linked CeCILL-B reference; its files are not
redistributed into the benchmark task. The TLA+ Examples file is cited and
linked rather than copied. The prompt and rationale are new CC BY 4.0 text.
The task-specific TSO module, bounded oracle, PlusCal realization, witnesses,
mutants, and curation evidence are newly authored Apache-2.0 benchmark
material.

## Disposition

Selected for the private pilot as an expert weak-memory task. Networkless
Docker verification is complete; independent expert review remains pending.
