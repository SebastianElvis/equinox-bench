# Nonblocking atomic commit: Fable 5 seed 1 at five million tokens

This is an early construction diagnostic. It is not an official benchmark
score.

Claude Code with Claude Fable 5 ran for 1,296.541 seconds, used 5,074,857
measured tokens, and made 37 tool calls. The runner stopped it at the
5,000,000-token limit. It did not reach the 90-minute or 300-call limits. The
requested 8 CPUs and 16 GiB RAM were available.

The partial candidate package was present and SANY-clean. Its TLC diagnostic
reached the separate 120-second evaluator limit. The bounded semantic checker
found that candidate behavior was not contained in the upstream behavior; the
reverse direction passed for the checked finite scope. Because generation was
terminated by the token limit, these facts describe the partial candidate and
must not be used as a completed-agent correctness result.

This run shows that five million measured tokens is too small for Fable 5 on
this task. The generation safety ceiling is therefore raised to 20,000,000
tokens. Wall time remains 90 minutes, tool calls remain 300, and resources
remain 8 CPUs and 16 GiB. Token use remains a reported efficiency measure.

Frozen evidence:

- `registry/frontier-raw-nonblocking-atomic-commit-claude-seed1-v1.json`
- `registry/frontier-diagnostic-nonblocking-atomic-commit-claude-seed1-v1.json`
- `registry/frontier-semantic-nonblocking-atomic-commit-claude-seed1-v1.json`
