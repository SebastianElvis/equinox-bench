# Lamport Bakery: Sol seed 1 provider exclusion

## Status

This attempted calibration slot is ineligible and must not enter any score
denominator. Codex CLI 0.144.6 invoked `gpt-5.6-sol`, but the provider rejected
the turn before inference because the account usage limit had been reached.
The reported reset time is July 25, 2026 at 11:25 AM.

The attempt ran for 2.422 seconds, used zero model tokens and zero tool calls,
and produced no candidate. Its `agent_error`, missing-package diagnostic, and
sidecar orchestration error are transport consequences, not benchmark
failures. Docker capacity was sufficient.

An earlier attempt with Codex CLI 0.142.5 was also excluded because that client
was too old for the requested model. The CLI was upgraded before this retry,
so the remaining blocker is provider capacity alone.

Raw artifacts remain excluded from Git. The retry hashes are:

- `run.json`: `270b8b7239df8430799c7fbec812418ee212f2d8dc14c7e46e2c7791d2a4e69d`
- `trajectory.jsonl`: `97609dd1c78705033a4615c0761ba2659a7193589bf0f4dc1b5e3850a5b90130`
- `stderr.log`: `867b26d179e648ff1f307c716bd8c066fe9ac499cf5f4157aae6c1bb160cbcb1`

The same seed slot must be rerun after capacity returns.
