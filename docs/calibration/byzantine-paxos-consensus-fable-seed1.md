# Byzantine Paxos consensus: Fable 5 seed 1

## Scope

This record documents an early breadth calibration run on
`byzantine-paxos-consensus`. The task exposes a very small abstract consensus
state machine. It is best interpreted as an easy, anchor-like abstraction, not
as a hard Byzantine Paxos protocol-synthesis task and not as an estimate of
performance on the 150-task benchmark.

The run used Claude Code 2.1.214, model `claude-fable-5`, and seed 1. The
locally retained, git-ignored evidence consists of `run.json`,
`trajectory.jsonl`, and `semantic-small.json` under the stable run directory
`results/breadth-agents/byzantine-paxos-consensus-claude-seed1-breadth/`.

## Resource result

The agent ran for 114.704 seconds, made 9 tool calls, and used 254,012
runtime-metered tokens under per-invocation accounting. The runner killed it
between invocations after the planned 250,000-token limit was exceeded.
Consequently:

- `termination_reason` is `token_limit` and the excess is 4,012 tokens;
- `agent_completed` and `budget_compliant` are false;
- `usage_verified` is false because termination occurred before a terminal
  provider usage record; and
- the result fails the planned mandatory budget gate.

The Docker preflight was sufficient. The requested allocation was 8 CPUs and
17,179,869,184 bytes (16 GiB); the daemon exposed 10 CPUs and 17,250,099,200
bytes.

## Candidate diagnostics

The retained candidate and generated configuration are SANY- and TLC-clean.
The post-run one-worker build diagnostic recorded 6 generated and 6 distinct
states. The earlier TLC call made by the agent itself used a different,
smaller local configuration and recorded 4 generated and 4 distinct states.
These are execution diagnostics only: neither result compares the candidate
with the upstream artifact.

The hidden small-scope behavioral comparison passed in both directions:

| Refinement direction | Generated states | Distinct states | Verdict |
|---|---:|---:|---|
| candidate behavior in oracle | 8 | 4 | pass |
| oracle behavior in candidate | 8 | 4 | pass |

Thus `semantic_equivalence_assessed` and `semantic_pass` are true for this
bounded comparison. The comparison does not establish unbounded equivalence,
exercise the complete mandatory gate suite, or turn the run into an official
pass.

## Interpretation

This run separates bounded semantic reconstruction from resource compliance:
the candidate reconstructed the tested abstract behavior, but missed the
planned token budget by 4,012 tokens. The breadth evaluator is diagnostic, so
`official_pass` and `semantic_score` remain null. This datapoint must not be
added to the four selected hard-task pilots or reported as a complete-set
score.
