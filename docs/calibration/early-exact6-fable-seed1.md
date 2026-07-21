# Early six-task Fable 5 diagnostic, seed 1

## Result

This is construction feedback, not an official score. Claude Code 2.1.216 with
`claude-fable-5` ran six exact-bound tasks using the old 45-minute, 250,000-
token, 100-tool-call profile.

| Task | Agent result | Tokens | Tools | Bounded semantic diagnostic |
|---|---|---:|---:|---|
| aiorwlock current production | Old token limit; candidate present | 272,954 | 7 | Passed both directions |
| auxiliary-variable lock | Completed | 49,762 | 5 | Passed both directions |
| cigarette smokers | Old token limit; candidate present | 258,448 | 7 | Passed both directions |
| client-centric 2PL | Old token limit; no candidate | 286,952 | 4 | Not run |
| MVCC termination | Old token limit; no candidate | 270,056 | 5 | Not run |
| TCP establishment | Provider connection closed; no candidate | 127,761 | 3 | Not run |

The first three tasks show that the old token limit was too small: two valid
candidates crossed it even though both bounded behavioral directions passed.
The two transaction tasks provide no semantic evidence because no
`Solution.tla` was produced. TCP is an infrastructure result because Claude
Code recorded `terminal_reason=api_error` after the provider connection closed.

The batch therefore provides no pass rate and no evidence that the last three
tasks are hard. They are being rerun with the current 60-minute, 500,000-token,
200-tool-call profile. All committed diagnostic records keep
`official_pass=null`.

## Evidence

Each task has a committed `frontier-diagnostic-...-v1.json` record and an exact
copy of its `run.json` under `registry/`. The diagnostic record also stores the
SHA-256 hashes of the excluded trajectory, stderr log, candidate, and bounded
semantic sidecar when present.
