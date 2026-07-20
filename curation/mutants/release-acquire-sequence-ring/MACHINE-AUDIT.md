# Machine-audit record

Final cache-insensitive task digest:
`sha256:1b9d3bee0182f6b3b7ac1a85a02451f3b511774b4ed651c8710169e4defa1a37`.

## Results

- `validate-task --private`: PASS.
- Observable contract lint: PASS for nine variables and four public aliases.
- Evaluator API audit: PASS across `Check.tla` and all 16 private
  configurations. Hidden checks depend only on constants, observables, raw
  manifest type expressions, and required actions/operators.
- Trace replay: 40/40 PASS (20 positive and 20 negative), with no timeouts.
- Mutants: 12/12 killed at the common pre-normalization digest
  `sha256:b2832c141d8476a6b156100c66c486935591b468c8be5f1788a0184b89e082a7`;
  `record-mutant-audit` normalized those records to the final digest above.
  No kill is timeout-only.
- Direct TLA+ golden: all ten gates PASS locally and in the pinned networkless
  image.
- Genuine translated PlusCal golden: all ten gates PASS locally and in the
  pinned networkless image.
- The three exhaustive public configurations explore the same projected
  state counts for direct and PlusCal: 241 generated / 129 distinct (small),
  3,081 / 1,161 (medium), and 21 / 17 (edge).
- Across the evaluator's parity basis, both forms explore exactly 4,346
  states.

## Runtimes

- Local: Homebrew OpenJDK 26.0.1, four evaluator workers.
- Container: Java 21 in
  `tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`,
  network disabled, four evaluator workers.

The authoritative artifacts are `trace-audit-final.json`, `audit.json`,
`api-audit-final.json`, `direct-local-final.json`,
`pluscal-local-final.json`, `direct-docker-final.json`, and
`pluscal-docker-final.json`.

## Scope qualification

This is a bounded operational release/acquire abstraction. It models
per-producer FIFO ordinary stores, atomic release visibility of a cell and
publication marker, and acquire-only consumer observations. It does not claim
full C11 axiomatic coverage (release sequences through RMWs, compiler
reordering, mixed-size races, undefined behavior, or out-of-thin-air
executions).
