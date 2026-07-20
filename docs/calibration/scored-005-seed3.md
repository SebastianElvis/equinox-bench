# Scored-005 seed-3 calibration

## Initial ineligible attempt

The initial seed-3 attempt is **ineligible** and does not occupy the official seed
slot. Claude Code 2.1.214 invoked the requested `claude-fable-5` model under
the recorded `seatbelt-repository-deny-v1` profile. It used 99,660 verified
tokens, seven tool calls, and 741.798 seconds. The process then received an
HTTP 429 `seven_day_overage_included` rejection with
`overageDisabledReason: out_of_credits`.

The provider rejection occurred immediately after the agent created the empty
submission directory and before it wrote any submission files. Consequently
there is no `submission.json`, no candidate specification, and no semantic
score. The runner correctly records `agent_completed: false`,
`termination_reason: agent_error`, and
`eligible_for_official_score: false`. Under the published baseline protocol,
provider-capacity and account-credit failures must be rerun with the same
model and seed rather than counted as model failures.

Evidence:

- `run.json`:
  `sha256:abf090e36c63216e6dfa66812d988b742c92c8c7f7009c4984a3388be7990660`
- `trajectory.jsonl`:
  `sha256:b5f27b7e42ec2aacdbfd7800251ddcec496128f74aa142198fe83880a4d27d48`
- `stderr.log` is empty:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

## Resource-attested rerun

The later rerun is the first post-attestation official result and now occupies
the Fable 5 seed-3 slot. Before launching Claude Code 2.1.214, the runner
attested 10 effective CPUs and 17,250,099,200 effective bytes against the
official request for 8 CPUs and 17,179,869,184 bytes. The agent used 259,358
runtime-metered tokens, nine tool calls, and 598.072 seconds. It exceeded the
250,000-token limit between model invocations and was terminated with
`termination_reason: token_limit`.

No `submission.json` or candidate specification was produced, so the run has
no semantic score. This is an eligible failed attempt: budget exhaustion and
an invalid package remain in the official denominator. Because Claude was
terminated before another provider response, terminal provider usage is
unavailable (`usage_verified: false`); the official per-invocation runtime
meter is what triggered the limit.

Attested-rerun evidence:

- `run.json`:
  `sha256:9c73e0b0dbbd89880365c6918fd65063d8ed429112d88025ad39c0367b69ccb1`
- `trajectory.jsonl`:
  `sha256:787fd950c9580fd34d69e8063774d7e346874b5acee1ed6040c4e88dcb55e191`
- `stderr.log` is empty:
  `sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

The official post-attestation summary therefore has one eligible run, zero
passes, and no verified three-run task result yet. Seeds 1 and 2 still require
resource-attested reruns.
