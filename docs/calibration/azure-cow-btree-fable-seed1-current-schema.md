# Azure CoW B+tree crash consistency: Fable 5 seed 1 current-schema run

## Result

This is selected-task post-fix evidence, not a complete-set score. Claude Code
2.1.214 with `claude-fable-5`, seed 1, used 288,984 runtime-metered tokens,
470.967 seconds, and six tool calls. The 250,000-token limit alone fails the
task, independently of package or semantic quality.

The candidate is executable: SANY passed, and TLC exhausted 808,216 generated
and 61,359 distinct states to depth 8. In the bounded semantic sidecar, oracle
behavior in candidate passed with 56 generated and 20 distinct states to depth
4. Candidate behavior in oracle failed after one step with 3 generated and 1
distinct state: the candidate permits a write-stage transition that the oracle
rejects.

Unlike the earlier pre-schema run, this semantic mismatch is valid evidence.
The prompt used here contains the exact page and in-flight record schemas, so
the mismatch cannot be attributed to unspecified field names. The selected
task therefore supplies both mandatory-resource failure and post-fix semantic
failure evidence. It does not establish any aggregate benchmark score.

## Frozen raw artifacts

Raw artifacts remain excluded from Git under
`results/breadth-agents-post-api-current-schema/azure-cow-btree-crash-consistency-claude-seed1-breadth`.
Their verified SHA-256 hashes are:

- `run.json`: `c16355b67e3d96b66d6834fd9f49204ce07180f81e871a23ddc9f6f65f2da605`
- `semantic-small.json`: `d2bf4fbd31390fa622557092484c63c4b8c9ebec80d4911648981a1c7120d603`
- `trajectory.jsonl`: `ea655f1d2a1b1a0a4a7964bd2fc42fa9a43d618742b66e7e26ab7d6c6ca588fc`
- `stderr.log`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `workspace/submission/Solution.tla`: `e3db47b3274d48281dbc4145a6d94d104cf47e6e3b338133b75d6521690de847`
- `workspace/submission/Solution.cfg`: `4e690f4c7aeef531231a7862b6ee45eba0e2ad0764c02e4a76ba89c8f10ce354`
- `workspace/task/prompt.md`: `eada7ddd8173924f51ca739438d8795349c9f128f09ca82dcaacae610c218c62`
