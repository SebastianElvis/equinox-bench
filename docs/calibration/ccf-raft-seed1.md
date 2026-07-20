# CCF Raft breadth calibration, seed 1

Date: 2026-07-21

Claude Code 2.1.214 with Fable 5 received only the structured CCF Raft
natural-language prompt, local TLA+ reference, and brokered tool wrappers. The
workspace did not expose the upstream CCF modules, provenance, task manifest,
semantic contract, or hidden finite scope. The run used the published
45-minute / 250,000-token / 100-tool-call limits and passed the 8-CPU /
16-GiB Docker resource preflight.

## Run and package result

The runner terminated Fable between invocations at the token limit after
1,800.475 seconds, 298,095 runtime-metered tokens, and four tool calls. The
agent produced only a 792-line `Solution.tla`, with SHA-256
`c78b04a31998d424217b5584235991321d8d465daa7ba7bb2948d73dbebac47b`.
It did not produce a configuration.

The standalone module passed SANY. The build-only diagnostic therefore
records a syntax pass, but no TLC execution occurred. Under the planned
mandatory package and resource gates, the attempt fails because it exceeds
the token limit and omits the executable configuration.

## Interface and bounded comparison

The candidate declared all 15 required state variables, but did not preserve
the exact constant and operator API. A lexical interface audit found 19
required constants absent and eight undeclared constant names added; it found
27 of 32 required action names and 12 of 35 other required operators.

The network-disabled bounded evaluator instantiated the committed CCF
contract against the candidate. Both directions stopped during SANY
instantiation because the required substitutions could not be completed; TLC
did not run. The recorded direction verdicts are
`infrastructure_error`, meaning package/API incompatibility rather than a
behavioral mismatch. The authoritative prototype fields remain:

- `semantic_equivalence_assessed: false`;
- `semantic_pass: null`;
- `semantic_score: null`; and
- `official_pass: null`.

## Interpretation

This is Fable's third mandatory resource/package failure across the current
hard breadth pilots, after VSR Revisited and the Azure buffer-pool wedge. Its
observed hard-pilot package success is therefore 0/3. That selected,
single-seed fraction is an early diagnostic, not a complete-set benchmark
score or evidence that semantic equivalence is hard: none of the three
candidates reached a behavioral comparison.
