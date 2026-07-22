# Practical SMR MultiPaxos: Fable 5 seed 1

## Result

This is a selected-task calibration result, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 1,515.753 seconds,
made four tool calls, and used 281,281 runtime-metered tokens. It exceeded the
mandatory 250,000-token limit and was terminated with `token_limit`.

The attempt produced no `Solution.tla`, so it also fails the package gate.
Candidate diagnostics and bounded semantic comparison were not possible. The
batch driver's semantic-sidecar error is the expected fail-closed consequence
of the missing package, not an evaluator failure. This run is evidence of a
mandatory resource/package failure only; behavioral equivalence remains
unassessed, and `official_pass` and `semantic_score` remain null.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `8f7f404d7e088133387bb2ed7c9405b5cf5e3c7902a23aa3e68fec8df52c70b9`
- `trajectory.jsonl`: `0a53eeffe3a94208182654562274e401022d447260fc754dd4a5f7e64e908ea1`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- batch result: `4c7eb439b781b48a02fda085c64c7d00432fb0cca7c4d19cada1ccadc44553db`
