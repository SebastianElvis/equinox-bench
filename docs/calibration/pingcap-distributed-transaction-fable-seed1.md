# PingCAP distributed transaction: Fable 5 seed 1

## Result

This is a selected-task calibration result, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 2,700.058 seconds,
made two tool calls, and used 60,813 runtime-metered tokens. It reached the
mandatory 45-minute wall-time limit and was terminated with
`wall_time_limit`.

The attempt produced no `Solution.tla`, so it also fails the package gate.
Candidate diagnostics and bounded semantic comparison were not possible. The
batch driver's semantic-sidecar error is the expected fail-closed consequence
of the missing package, not an evaluator failure. This run is evidence of a
mandatory wall-time/package failure only; behavioral equivalence remains
unassessed, and `official_pass` and `semantic_score` remain null.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `d1a22c201afb32efb7d4d368b76608205e9b8f7fbc0276a587e28f19d78676af`
- `trajectory.jsonl`: `f659c2cbac407cd57b47c4c24a90e05fcb360c7e711c8b7d96dae2c6d6490528`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- batch result: `5fd96d0e971d007c0dea847759d716cc4e5e14479ecac9cf7d8d66cd9df20958`
