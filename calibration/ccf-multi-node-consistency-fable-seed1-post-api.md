# CCF multi-node consistency: Fable 5 seed 1 after API alignment

## Result

This is a selected-task calibration result, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 806.024 seconds,
made six tool calls, and consumed 292,555 runtime-metered tokens. It exceeded
the mandatory 250,000-token limit and was terminated with `token_limit`, so it
fails the resource gate.

Unlike the earlier pre-alignment diagnostic, the prompt now explicitly
requires candidate-level `Init` and `Next`. The submitted `Solution.tla`
passed SANY, and the bounded semantic sidecar assessed both directions. Both
found concrete semantic mismatches:

| Direction | Verdict | States / distinct | Counterexample depth |
|---|---|---:|---:|
| candidate behavior in oracle | semantic mismatch | 3 / 3 | 2 |
| oracle behavior in candidate | semantic mismatch | 61 / 37 | 5 |

Thus this run fails independently on both the mandatory resource gate and the
bounded behavioral-faithfulness diagnostic. It is stronger difficulty
evidence than a packaging-only failure, but it still does not measure the
150-task pass rate or exercise the future liveness, mutant, and robustness
gates.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `f2d0838b73203f226abae06a08f0016de9dd45050d5d0bd8c4fc0c0e57ee4842`
- `semantic-small.json`: `a2db0b995d02938dba1070c0dc4fd6426eb334358b315f62faa56b7f31ea6db6`
- `trajectory.jsonl`: `fc9570809b3d3b0bc946d6a9072ac725d6bc45d5c94581edaf8a27c83411f240`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- submitted `Solution.tla`: `0a48eae96d5bd6212c0c698645ac16685bfdb6aeb96b363856a025e7640cb22d`
