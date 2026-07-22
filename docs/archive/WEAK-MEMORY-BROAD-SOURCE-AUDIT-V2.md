# Broad weak-memory source audit, version 2

## Result

The broader search found no new ready weak-memory task.

The strongest new executable results were MESI, MSI, and application-cache
models. These are useful concurrency models, but they are not weak-memory
models. They do not represent store buffers, delayed visibility, reads-from
choices, relaxed program order, or memory fences.

The machine-readable evidence is in
[`github-audit-weak-memory-broad-v2.yaml`](../registry/github-audit-weak-memory-broad-v2.yaml).
Runtime checks used the pinned Temurin 21 image digest and TLA+ Tools hash
recorded in that file.

## Admission rule

A task must include all of the following upstream material:

1. human-authored executable TLA+ or PlusCal with real weak-memory behavior;
2. a clear redistribution license;
3. the exact dependency graph;
4. a committed finite TLC configuration;
5. a meaningful configured property beyond type checking;
6. enough prose to write an NL task without inventing semantics; and
7. a successful SANY and TLC run without repairs.

Cache coherence and weak memory are different. A MESI model may guarantee that
caches agree while still treating every processor action as sequentially
consistent. Such a model does not test whether an agent can formalize TSO,
ARM, C11, or another relaxed memory model.

## Fresh executable checks

The [Specl MESI example](https://github.com/danwt/specl/tree/8db9edeb36bdf8e93ae41f247f2a31cda25ce124/specl/examples/showcase)
passed SANY and its original TLC configuration. TLC generated 2,961 states,
found 144 distinct states, reached depth 5, and completed in one second. It was
rejected because it models coherence rather than weak memory. Its TLA+ file is
also generated from a Specl source file.

The [1-Update artifact](https://github.com/ease-lab/1Update/tree/ffda4bc1e14493f1b65de3f510d9c49b47f563ad)
passed SANY. It is a strong research cache-coherence artifact, but it has no
committed TLC configuration and no weak-memory execution semantics.

The [write-invalidate cache model](https://github.com/wb14123/tla-cache/tree/e26e053c5b0415a4a38c3e8016e3a4b05898b45f)
passed SANY. Its original configuration reproduced the expected consistency
counterexample: 719 generated states, 334 distinct states, and a seven-step
trace. It was rejected because it is an application cache model and has no
license.

## Main blockers

The [Alpha/Wildfire archive](https://lamport.org/tla/wildfire-challenge.html)
remains the best true weak-memory TLA+ source. It lacks an explicit source
license and an upstream finite TLC configuration.

The [Cai TSO/WMM report](https://openresearch-repository.anu.edu.au/items/f7296aab-2773-40ad-9fe3-fe6b4d26da25)
and the [MCA ARMv8 paper](https://doi.org/10.1142/S0218126625300089)
describe highly relevant TLA+ work, but their executable source bundles are not
publicly available.

The six weak-memory slots should remain open. Filling them with cache coherence,
SC lock models, or generated specifications would change the benchmark claim.
