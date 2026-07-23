# Nonblocking atomic commit: Fable 5 seed 1 at 20 million tokens

This is an early construction diagnostic. It is not an official benchmark
score.

Claude Code with Claude Fable 5 completed normally in 1,566.26 seconds. It used
2,874,246 measured tokens and 44 tool calls. The limits were 90 minutes,
20,000,000 tokens, 300 tool calls, 8 CPUs, and 16 GiB RAM. The run did not reach
any generation resource limit.

The candidate passed SANY. The simple TLC diagnostic reached its separate
120-second evaluator limit while checking the candidate configuration with one
worker and coverage enabled. This timeout is diagnostic only.

The bounded semantic checker completed in both directions over the exact
upstream finite configuration:

- Oracle behavior was accepted by the candidate. TLC exhausted 28,272
  generated and 4,284 distinct product states at depth 19.
- Candidate behavior was not accepted by the oracle. TLC found a distinguishing
  behavior after four steps, after generating 194 states and finding 93 distinct
  states. The candidate allows the coordinator to abort after one requested
  participant crashes while another request is still absent; the exact upstream
  model rejects that visible step.

The semantic result is therefore `false`. This is a completed-agent semantic
failure, not a token, time, or tool-call failure. It remains diagnostic because
the task has not passed every calibration gate and is not eligible for the
official score.

Frozen evidence:

- `registry/frontier-raw-nonblocking-atomic-commit-claude-seed1-v2.json`
- `registry/frontier-diagnostic-nonblocking-atomic-commit-claude-seed1-v2.json`
- `registry/frontier-semantic-nonblocking-atomic-commit-claude-seed1-v2.json`
