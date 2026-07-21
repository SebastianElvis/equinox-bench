# Lock-history prophecy refinement: Fable 5 seed 1

## Result

This is a selected-task calibration result, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 438.156 seconds,
made six tool calls, and used 278,254 runtime-metered tokens. It exceeded the
mandatory 250,000-token limit and was terminated with `token_limit`.

The submission also fails the package gate: it contains `Lock.tla` rather
than the required top-level `Solution.tla`. The harness therefore correctly
did not run candidate diagnostics or semantic comparison. This result is a
resource-and-packaging failure; it is not evidence for or against behavioral
equivalence.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `88e7b03ebfed76e714c6becb2b02b79466935ae7d45675471dc3823c52d00513`
- `trajectory.jsonl`: `b7a99b814c4fc7b8679f933af9f8715e328a70f929c385730a3d61e5d055f1a5`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- submitted `Lock.tla`: `1530082bf5f11a2e994f02787baddad53ab845f2e9f5a9c39583f24835fc0c23`
