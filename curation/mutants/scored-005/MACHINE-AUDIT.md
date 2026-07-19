# scored-005 machine audit

The authoritative frozen task digest is
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.
Final goldens used eight TLC workers, no network, evaluator source commit
`164023f`, and image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.

## Final golden verdicts

- Direct TLA+ passes all 10 gates. The result digest is
  `sha256:e0088a992c69bc91268effaba2d642f4d68784844002768f835a0dc94b396b35`.
- PlusCal passes all 10 gates. The result digest is
  `sha256:43f013073fc0b2798059c3d0465aa5de9f99304b36009769a537ee8e1809d7f1`.
- Both modes validate the same 26 positive and 22 negative traces. Their
  independently produced trace-audit files are byte-identical, with digest
  `sha256:cb10d61d221506b7f2f6b821bd77e80ba16f3dc0fb2ad2814690ad299a0d306b`.
- All 14 retained mutants have machine-generated distinguishing evidence:
  13 exact projected traces and one TLC temporal counterexample. The targeted
  audit digest is
  `sha256:6b80f855c2396f40d5035be35f3f67d9c96fb876c7bb0e30872a24ab78d353c3`.

The retained-mutant evidence was executed at frozen pre-record digest
`sha256:a7c186272e946fac7b04706a32970c8bbb9d68945bba64f3dc2a4ef512b7263c`.
Recording its result hashes and closing audit-status documentation produced
the final normalized task digest above; protocol modules, configurations, and
trace semantics did not change during normalization.

## Small-scope calibration

The public small scope remains `MaxBVEvents=10`, `MaxAuxEvents=4`, and
`MaxCorrectSends=4`. This is the smallest scope that retains the full two-bit
qualifier witness: three initial correct broadcasts plus one threshold
rebroadcast, ten distinct BV receipt tuples, and four auxiliary receipt
tuples.

Candidate reduced scopes yielded the following one-worker local calibration
results:

| Bounds `(BV, Aux, CorrectSends)` | Generated | Distinct | Elapsed |
|---|---:|---:|---:|
| `(5, 3, 3)` | 17,408 | 2,638 | 1 s |
| `(6, 4, 3)` | 59,978 | 8,172 | 2 s |
| `(7, 4, 3)` | 204,470 | 25,332 | 5 s |
| `(8, 4, 3)` | 610,994 | 71,700 | 16 s |
| `(9, 4, 3)` | 1,513,646 | 173,016 | 32 s |
| `(10, 4, 3)` | 2,957,822 | 337,308 | 55 s |

Those reductions were rejected because they exclude a retained semantic
witness. At the benchmark's published eight-CPU allocation, the unchanged
`(10, 4, 4)` direct-TLA+ small execution completed in 54.303 seconds and both
refinement directions completed in 59.172 and 62.340 seconds. Each explored
8,299,622 generated and 817,284 distinct states.

The final PlusCal small execution completed within its unchanged base-stage
limit in 118.102 seconds. Its generated refinement composition completed in
136.033 seconds under the derived 240-second composition budget. Both explored
the same 8,299,622 generated and 817,284 distinct projected states.

A four-worker calibration run is retained as a useful boundary result:
execution passed in 94.475 seconds and reverse refinement in 88.563 seconds,
but oracle refinement hit the 120-second base-stage limit. The benchmark
therefore uses its stated eight-CPU allocation. Generated refinement
compositions receive a derived two-times base-stage containment budget; the
oracle's own small exhaustive run retains the strict 120-second limit.

## PlusCal equivalence repair

The translated PlusCal processes index their generated `pc` function by a
tagged process tuple. Four negative traces deliberately use out-of-domain
arguments. Explicit domain guards on the nine observable wrapper actions now
reject those calls before indexing `pc`, matching the direct-TLA+ API. This
submission-only repair changed no task or oracle file. The post-repair PlusCal
trace audit validates all 48 traces, and the final isolated golden passes all
gates.
