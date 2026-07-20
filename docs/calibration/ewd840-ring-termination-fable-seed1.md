# EWD 840 ring termination: Fable 5 seed 1

## Scope

This record documents a breadth diagnostic on `ewd840-ring-termination`. The
run used Claude Code 2.1.214, model `claude-fable-5`, and seed 1. Its locally
retained, git-ignored evidence consists of the runner record, trajectory,
candidate, and bounded semantic comparison under the stable run directory
`results/breadth-agents/ewd840-ring-termination-claude-seed1-breadth/`.

This run used the pre-clarification prompt. Commit `5f3eaa5` subsequently
specified the exact color literals and action signatures and explained the
source `Inv` and `TDSpec` semantics. The candidate's property-level failure is
therefore not task-difficulty evidence.

## Resource result

The agent ran for 451.877 seconds, made 5 tool calls, and used 274,591
runtime-metered tokens under per-invocation accounting. The runner killed it
between invocations after it exceeded the planned 250,000-token limit by
24,591 tokens. Accordingly, `termination_reason` is `token_limit`, while
`usage_verified`, `agent_completed`, and `budget_compliant` are false.

Docker capacity was sufficient. The requested allocation was 8 CPUs and
17,179,869,184 bytes (16 GiB); the daemon exposed 10 CPUs and 17,250,099,200
bytes.

## Candidate diagnostics

SANY parsed and semantically processed the candidate successfully. The
post-run TLC build diagnostic then failed with exit code 255 after 1,025
generated and 1,025 distinct states. The candidate invented a local
reimplementation of the abstract termination-detection specification and put
the derived Boolean operator `terminationDetected` in `tdvars` as though it
were state. TLC consequently reported that identifier `tpos` was undefined at
line 113 while evaluating the derived operator in that context.

This failure concerns the candidate-authored `TDSpec`, whose required
refinement semantics were not explained by the prompt used for the run. It
must not be used to infer that the clarified task is hard.

The separate hidden small-scope comparison of the main observable `Init` and
`Next` behavior passed in both directions:

| Refinement direction | Generated states | Distinct states | Verdict |
|---|---:|---:|---|
| candidate behavior in oracle | 2,303 | 302 | pass |
| oracle behavior in candidate | 2,303 | 302 | pass |

Thus `semantic_equivalence_assessed` and `semantic_pass` are true for the
bounded main behavior. This comparison does not validate the candidate's
`TDSpec`, prove unbounded equivalence, or run the complete mandatory gate
suite.

## Interpretation

The durable result is resource diagnostic evidence: the attempt exceeded the
planned token budget by 24,591 tokens despite reconstructing the tested
bounded `Init`/`Next` behavior. The property-execution failure arose under an
underspecified pre-clarification prompt and must be rerun against the current
prompt before drawing task-difficulty conclusions. The breadth evaluator is
diagnostic, so `official_pass` and `semantic_score` remain null. This is
neither a completed hard pilot nor a complete benchmark score.
