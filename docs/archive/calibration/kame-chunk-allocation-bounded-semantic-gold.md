# KAME chunk-allocation bounded semantic gold check

Date: 2026-07-21

## Source and API audit

The transition system is the imported KAME
`ChunkAlloc_microscopic.tla` at commit
`0cd6abf5a65baa5d99267e6cb7b268e0a120dccc`. The task manifest pins the
module SHA-256 as
`be943f79ab63ea755f7d667ef28f659a55e95fa398b0cc01cd73300c7bef687b`.
No protocol transition was authored or modified for this sidecar.

The observable-interface audit found that all six constants, twelve variables,
fifteen parameterized actions, and seventeen other required operators in the
prompt are declared by the pinned module with the advertised names and
arities. The semantic contract projects the complete upstream state vector;
it does not omit source state or introduce an auxiliary state constraint.

Two prose defects were repaired directly from the source. A slot is a
word/bit pair, rather than a “slot pair,” and `O_OwnerRelease` requires the
packed owner bit to be set but does not guard on `flagsPacked.alive`. The
observable API itself required no rename, addition, or deletion.

## Finite scope

The curator sidecar uses:

- `Threads = {owner, freer}` and `OwnerThread = owner`;
- `NumWords = 2`;
- `BitsPerWord = 2`;
- `MaxOps = 2`;
- `Null = Null`.

These cardinalities match the imported upstream checker configuration while
using descriptive model values. They are also the smallest source-grounded
combination retained after scope experiments: two threads are required for
the nonowner cross-free path; the source says the investigated delayed-count
race needs at least two words; two bits exercise the branch where clearing or
adding a bit leaves a word nonempty; and two operations exercise a second
allocation and CAS retry. The one-operation and one-bit experiments omitted
those paths.

The exact upstream module was separately checked with the same constants, all
five source invariants, deadlock checking disabled, and TLC action coverage.
TLC exhausted 4,317 generated / 2,250 distinct states at depth 22 in under one
second. Every named source action was reached. Notable coverage included:

- 96 `A_CAS` transitions, including 8 CAS-retry transitions;
- 356 `A_BumpCount` transitions, including 100 executions of the
  already-nonempty-word branch;
- 504 `F_FlushBit` transitions, including 120 executions where the word
  remained nonempty;
- 504 cross-enqueue, 31 owner-release, 377 owner-exit, and 41 reclaim
  transitions.

No source invariant failed.

## Gold comparison

The bounded bidirectional evaluator ran in a network-disabled container using
image ID `sha256:94316897529011dc60e1f94c4ee35fc59844da70c20cf7e9ead72bedf8a73ad9`
and the pinned TLA+ Tools 1.7.4 JAR:

`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

The gold candidate was the pinned source module with only
`MODULE ChunkAlloc_microscopic` changed to `MODULE Solution`. Both exhaustive
identity-refinement directions completed:

- oracle behavior in candidate: 6,567 generated / 2,250 distinct states,
  depth 22, TLC duration 0.811 seconds;
- candidate behavior in oracle: 6,567 generated / 2,250 distinct states,
  depth 22, TLC duration 0.854 seconds.

SANY passed in both directions. The evaluator returned
`semantic_pass: true`, `semantic_equivalence_assessed: true`, and
`official_pass: null`. Each direction had a 120-second limit.

## Limitations

- This sidecar establishes finite identity refinement over the complete
  upstream state vector in one scope; it does not prove unbounded equivalence.
- The wrapper compares `Init` and `Next`. The separate source-only run checks
  the five imported safety invariants, but candidate-authored property quality
  is not assessed here.
- The source defines no fairness, and this sidecar makes no liveness claim.
- The scope does not reach the “no slot free in the saved snapshot” branch:
  two owner operations cannot fill four slots. Increasing `MaxOps` would cover
  it at the cost of a larger state space.
- The semantic result is diagnostic only. It does not add negative traces,
  mutants, robustness scopes, auxiliary-state projection, or an official task
  verdict.
