# Frontier baseline protocol

Use the supervised CLI runner for every official trajectory:

```sh
uv run tlabench run-agent tasks/private/anonymous-001 \
  --agent codex --model gpt-5.6-sol --run-seed 1

uv run tlabench run-agent tasks/private/anonymous-001 \
  --agent claude --model claude-fable-5 --run-seed 1
```

The runner provides only the public task, quick reference, and pinned TLA+
Tools. It creates an anonymous workspace outside the repository and places the
model process under the recorded `seatbelt-repository-deny-v1` profile, which
denies every repository read and write. The workspace is copied into the result
record only after the model exits. SANY, TLC, and PlusCal calls are brokered
into a separate container with `--network none`, 8 CPUs, 16 GB RAM, and no
capabilities. The agent process is terminated after 45 minutes, 250,000 total
tokens, or 100 tool events.

An official run must have all of the following:

- exact requested model and CLI version recorded;
- exact filesystem sandbox profile recorded;
- successful CLI terminal event and exit code zero;
- final usage record present;
- all three budgets satisfied;
- valid declared submission package;
- separate evaluator result.

Provider capacity failures and missing provider responses are ineligible and
must be rerun with the same model and run-seed slot. Budget terminations,
malformed packages, and semantic failures are eligible failed attempts and
remain in the denominator. No failure is silently replaced by a fallback model.

Use `tlabench summarize-agent-runs RESULTS` to audit eligibility. A task enters
the official mean pass@1 only after three distinct eligible run seeds exist.
The under-40% release criterion applies separately to both requested frontier
models on the complete scored set, not to the public anchors or an incomplete
pilot.
