# Scored-005 seed-3 calibration

## Claude Code / Fable 5

The seed-3 attempt is **ineligible** and does not occupy the official seed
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

The official `scored-005` Fable record therefore still contains only the two
eligible failed attempts at seeds 1 and 2. Seed 3 remains pending until Fable 5
capacity or credits are available.
