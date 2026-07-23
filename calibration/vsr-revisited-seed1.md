# VSR Revisited breadth calibration, seed 1

Date: 2026-07-21

This paired run is an early hard-task calibration on the artifact-derived
`vsr-revisited` package. It used the supervised breadth runner, the published
45-minute / 250,000-token / 100-tool-call limits, and the repository-denying
agent sandbox. Both evaluator launches attested at least 8 CPUs and 16 GiB.
The agents received the structured natural-language prompt and local TLA+
quick reference, but not the upstream oracle, provenance, manifest, semantic
contract, or finite oracle configuration.

The breadth runner and bounded semantic comparator are diagnostic prototypes.
They deliberately record `official_pass: null`; this report does not convert
their outputs into an official benchmark score.

## Results

| Agent/model | Runtime | Tokens | Tools | Candidate diagnostic | Bounded semantic comparison |
|---|---:|---:|---:|---|---|
| Codex 0.142.5 / GPT-5.6 Sol | 2,700.287 s | unavailable after forced termination | 59 | SANY passed; TLC failed after 3 distinct states | not assessed: observable API mismatch |
| Claude Code 2.1.214 / Fable 5 | 1,664.641 s | 289,603 runtime-metered | 5 | SANY passed; no configuration, so TLC was not run | not assessed: observable API mismatch |

GPT-5.6 Sol reached the wall-time limit and was killed before a successful
terminal event, so its CLI did not provide authoritative post-hoc token usage.
Its 1,237-line candidate had SHA-256
`54cbaf94db0c571038a345cc6372df28515bb4f616b526487b55d0acabbc38e6`.
The delivered `Solution.cfg` started TLC, but the candidate's `TypeOK`
attempted to enumerate a record field whose value set was `Nat`; TLC stopped
after two generated / three distinct states. The model also declared a
different state API (`replica_log`, `replica_view`, and related names) and
different message constants from the exact interface in the prompt. The
bidirectional wrapper therefore failed during SANY instantiation with missing
substitutions. This is an interface/package failure, not evidence of a
semantic mismatch between two executable models.

Fable 5 was terminated between invocations after exceeding the token budget.
Its 783-line candidate had SHA-256
`26560e514497b67c4b64adf91be36950a4357674b8de07f981e9c9bddfa38aa3`.
It produced only `Solution.tla`, with no `Solution.cfg`. The module passed
SANY and used almost all required observable names, but renamed the required
`rep_last_normal_view` variable to `rep_last_normal_view_number`. Both bounded
wrapper directions consequently failed during SANY instantiation: the
required name was not a legal substitution target and the replacement name
was left unsubstituted. Semantic equivalence was therefore not assessed.

## Interpretation

Under the planned all-mandatory-gates rule, both delivered packages fail this
task: each exceeded a resource budget and each violated the exact submission
interface; Sol additionally delivered a failing executable configuration and
Fable omitted one. The prototype nevertheless keeps the authoritative fields
null because it does not yet implement every official gate.

This run establishes resource and interface difficulty for one hard VSR task.
It does **not** establish bounded behavioral difficulty, because neither
candidate reached the refinement checker, and it does not estimate a
150-task score or prove the less-than-40% release condition. The next pilots
must retain exact-interface failures in the denominator while separately
measuring semantic quality whenever a candidate is executable.
