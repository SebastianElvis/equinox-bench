# Nonblocking atomic commit: Sol seed 1 at two million tokens

This is an early construction diagnostic. It is not an official benchmark
result and does not contribute to a pass rate.

## Run

- Task: `nonblocking-atomic-commit`
- Agent: Codex CLI 0.144.6
- Model: `gpt-5.6-sol`
- Seed: 1
- Generation limit: 90 minutes, 2,000,000 measured tokens, 300 tool calls,
  8 CPUs, and 16 GiB
- Duration: 727.663 seconds
- Measured tokens: 2,411,062
- Tool calls: 29
- Termination: `token_limit`
- Budget compliant: no

The run ended after crossing the token limit. The compact diagnostic therefore
classifies it as an agent resource error. It is not a semantic failure.

## Candidate diagnostic

The candidate passes SANY and its own TLC configuration. TLC generates 10,512
states, finds 4,284 distinct states, and reaches depth 19. Its candidate action
labels have nonzero coverage.

The candidate does not export the required `Init` and `Next` names. Both
bounded semantic wrappers stop during SANY because those names are absent.
Semantic equivalence is therefore unassessed in both directions. This is
useful evidence about prompt/API compliance, but it cannot establish either a
correct or incorrect protocol model.

## Resource-policy consequence

The two-million-token cap stopped this run after only about twelve minutes and
29 tool calls. Before the official seed schedule is frozen, the generation
token limit should be raised and tested on both frontier systems. The wall-time
and tool-call limits did not constrain this run.

## Frozen evidence

- Raw run: `registry/frontier-raw-nonblocking-atomic-commit-codex-seed1-v1.json`
- Compact diagnostic:
  `registry/frontier-diagnostic-nonblocking-atomic-commit-codex-seed1-v1.json`

The compact record stores hashes for the raw run, trajectory, stderr,
candidate, and semantic diagnostic. Hidden candidate files and trajectories
are not used as official scoring evidence.
