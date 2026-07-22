# Paxos model checker: Fable 5 seed 1

## Result

This is a selected-task calibration result, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 785.319 seconds,
made four tool calls, and used 275,532 runtime-metered tokens. It exceeded the
mandatory 250,000-token limit and was terminated with `token_limit`.

The attempt produced no `Solution.tla`, so it also fails the package gate.
Candidate diagnostics and bounded semantic comparison were not possible. The
batch driver's semantic-sidecar error is the expected fail-closed consequence
of the missing package, not an evaluator failure. This run is evidence of a
mandatory resource/package failure only; behavioral equivalence remains
unassessed, and `official_pass` and `semantic_score` remain null.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `ef6d5aac3878002fade3e683178ac33165f971af7a16cc9d23e31ccb437ddbdc`
- `trajectory.jsonl`: `3c4fb3b23c6d6d26f17e3aea0f40c8830758642b698bde270d55b22f9f611d8c`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- batch result: `7a6d233be9e386744d97ff98dcb0ac9c56f8d0c5d1f3ee3b7f42c7336c7ace41`
