# Abstract thread barrier: Fable 5 seed 2

## Status

This is a corrected-prompt, post-resource-attestation breadth-calibration
datapoint for the upstream-derived `abstract-thread-barrier` anchor. It is not
an official task pass and does not contribute to a 150-task score.

The run used Claude Code 2.1.214 with `claude-fable-5`, seed 2. It ran for
124.446 seconds, made nine tool calls, and accumulated 265,920
runtime-metered tokens under per-invocation accounting. The supervisor killed
the process between invocations after observing that the 250,000-token limit
had been exceeded. Consequently:

- `termination_reason` is `token_limit`;
- `agent_completed` and `budget_compliant` are false;
- `usage_verified` is false because the process was killed between
  invocations;
- `official_pass` and `semantic_score` remain null because this is a breadth
  diagnostic.

The Docker preflight was sufficient. The evaluator requested 8 CPUs and
16 GiB (17,179,869,184 bytes); the daemon exposed 10 CPUs and
17,250,099,200 bytes.

## Candidate diagnostics

Despite the budget failure, the generated candidate was executable:

| Check | Configuration | Result |
|---|---|---|
| SANY | candidate `Solution.tla` | passed |
| TLC | candidate `Solution.cfg`, `N = 3` | passed; 14 generated states, 8 distinct |
| Oracle behavior in candidate | hidden finite configuration, `N = 6` | passed; 258 generated states, 64 distinct |
| Candidate behavior in oracle | hidden finite configuration, `N = 6` | passed; 258 generated states, 64 distinct |

The current bounded evaluator therefore reports `semantic_pass: true` and
`semantic_equivalence_assessed: true` in both refinement directions. This
shows that the anchor itself is solvable by Fable 5 under the corrected prompt
at the tested finite scope. It does not override the mandatory budget gate:
under the planned benchmark criterion, seed 2 fails because it exceeded the
250,000-token cap.

The semantic result is bounded safety evidence only. It does not cover the
full planned safety, liveness, fairness, mutant, robustness, or multi-scope
gate suite, and it must not be promoted to an official score.

## Prompt history

Seed 1 used the pre-fix prompt, whose observable-thread semantics were
ambiguous. That trajectory is not evidence about task difficulty and must not
be compared with this corrected-prompt run as an independent seed. Commit
[`c520bc2`](https://github.com/SebastianElvis/fv-agent-bench/commit/c520bc2)
clarified the abstract barrier observable semantics before seed 2 was
launched.

## Interpretation

This result is a separate anchor/resource datapoint, not another hard-task
pilot. Its value is diagnostic:

1. bidirectional bounded equivalence demonstrates that the corrected task is
   semantically attainable;
2. the token cap still rejects the run under the planned mandatory gates;
3. anchor semantic success is evidence against general task infeasibility,
   but one seed cannot establish the required release-wide anchor success
   rate.
