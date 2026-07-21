# Two-Phase Commit: Fable 5 seed 1

## Result

This is a selected-task calibration result, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 167.530 seconds,
made six tool calls, and used 258,685 runtime-metered tokens. It exceeded the
mandatory 250,000-token limit and was terminated with `token_limit`, so the
task does not receive an official pass.

The candidate was nevertheless substantive: SANY and its submitted TLC
configuration passed, and both bounded semantic directions matched the
upstream oracle. Each comparison reached 288 distinct states at depth 11
(1,434 generated states in the product wrapper). This makes the task a useful
anchor/resource discriminator rather than a hard semantic task at this finite
scope.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `4ae665d34e6c694e599875339f7afdff1bbd441193d214302cbf686ff2e80b1e`
- `semantic-small.json`: `0f784ca007b6d8c99a1d12a8d92f2af52baffe67002e13ac5ac2bfffb10fc514`
- `trajectory.jsonl`: `57d60bba386c9c45bb8e9f86ca03f69e274f25617c74fef83009d9eab365ad7c`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- submitted `Solution.tla`: `85122a6038229cb250a39c7ea578ae90423b239196790446b3c6b85a4ee9ede2`
- submitted `Solution.cfg`: `f5d0fb8e44e5951cb24100bc7c3f7f990eda9f56897e18b5aca2975d431acf87`
