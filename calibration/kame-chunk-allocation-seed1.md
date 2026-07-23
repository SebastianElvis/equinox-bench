# KAME chunk-allocation breadth calibration, seed 1

Date: 2026-07-21

Claude Code 2.1.214 with Fable 5 received the structured KAME allocator
prompt and local TLA+ reference under the published 45-minute /
250,000-token / 100-tool-call limits. The sandbox exposed no upstream source,
provenance, manifest, semantic contract, or oracle scope. Docker preflight
confirmed the required 8 CPUs and 16 GiB.

The runner terminated Fable between invocations after 530.167 seconds,
282,376 runtime-metered tokens, and five tool calls. It produced no
`Solution.tla` or other submission file. Both the candidate diagnostic and
the separate network-disabled semantic invocation failed closed with:

```text
candidate must contain exactly one top-level Solution.tla
```

No syntax, execution, interface, or behavioral comparison was possible.
The prototype preserves `semantic_equivalence_assessed: false`,
`semantic_score: null`, and `official_pass: null`. Under the planned
mandatory gates, this is a resource/package failure because the run exceeded
the token limit and delivered no package.

This is Fable's fourth mandatory resource/package failure across the selected
hard breadth pilots (VSR Revisited, Azure buffer-pool wedge, CCF Raft, and
KAME allocation), for an observed package success of 0/4. The selected,
single-seed fraction is not a complete-set benchmark score and says nothing
about behavioral equivalence when a valid candidate exists.
