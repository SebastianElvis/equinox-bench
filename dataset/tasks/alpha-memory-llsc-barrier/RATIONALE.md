# Alpha LL/SC with barrier ordering

## Summary

This task admits only load-locked, store-conditional, and memory-barrier
requests from the upstream Alpha request language. It composes reservation
pairing and interference semantics with cross-address barrier order.

## Why selected

This is semantically distinct from LL/SC alone: `BeforeOrderOK` requires any
request before an intervening `MB` to precede every later request from that
processor, including LL/SC operations to different addresses. It is also
strictly narrower than the full Alpha task because ordinary reads and writes
are not admitted by the task environment.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `unknown` | the source license is provisional. |
| `bounded_execution` | `not_satisfied` | the pinned source executed no finite configuration. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | a semantic validation record is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `source_record` is `unknown`: the source license is provisional.
- `bounded_execution` is `not_satisfied`: the pinned source executed no finite configuration.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: a semantic validation record is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Source record

Every TLA+ file is byte-identical to the archive. The `{LL, SC, MB}` request
restriction is an environment scope stated in prose; no upstream transition
or definition was edited.

Status is `license_pending_private_only`. This is a project
handling restriction, not a grant of rights. The archive has no explicit
redistribution license, so the task is not release-eligible.

No finite TLC configuration is included. The action-valued request and
response interface constants require a TLA+ environment module, and authoring
that transition semantics is outside this byte-preserving intake.

**References.**

- [Direct upstream archive](https://lamport.org/tla/wildfire-challenge.zip)
- [Challenge description](https://lamport.org/tla/wildfire-challenge.html)
- Archive SHA-256: `d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`
- Executable root: `InnerAlpha.tla`
- Dependencies: `AlphaInterface.tla`, `AlphaConstants.tla`
