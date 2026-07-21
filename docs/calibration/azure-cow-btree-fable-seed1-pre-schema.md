# Azure CoW B+tree crash consistency: Fable 5 seed 1 pre-schema run

## Result

This selected-task run used the pre-clarification prompt and is not semantic
difficulty evidence. Claude Code 2.1.214 with `claude-fable-5`, seed 1,
produced a SANY/TLC-clean candidate after 286,713 runtime-metered tokens,
369.771 seconds, and six tool calls. It therefore fails the mandatory
250,000-token gate; Docker capacity was sufficient.

The semantic sidecar rejected both directions after the first `Fault` step.
The candidate used reasonable record-field aliases (`addr`, `valid`, `kv`),
while the source uses `lba`, `ok`, and `entries`. The prompt specified the
meaning of those fields but did not specify their names, even though the
bounded evaluator compares the observable records structurally. Commit
`2584b6e` now declares the exact page and in-flight record schemas. The
pre-clarification semantic mismatch is excluded; a current-prompt rerun is
required. The token-limit failure remains valid resource evidence.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `2d5ffd1c0c902afd6f06f6361164d921927e2f995fa2fc78ca0332af10843356`
- `semantic-small.json`: `a9aafe40baf5372a5bf276315c462d730d1add711c8873ee67d1d193dadffe24`
- `trajectory.jsonl`: `12b6a731147d8889134c808b3e0618ab826332fb5738a174735c1253148c6b20`
- `Solution.tla`: `d2cb0f05cf5f8a295d9f1b8c09d11a48c3a7b5dd3914fa575a30fd46f9339bd3`
- batch result: `03053095668c607e4a1062a4ef06487122e434c2d8616abdc2fbd0da1829d99b`
