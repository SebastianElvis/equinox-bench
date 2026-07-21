# Coordination replacement search, v2

Date: 2026-07-21

## Result

No new election, membership, clock, snapshot, failure-detector, or termination
package passed every strict source gate. I did not weaken a gate to fill that
category.

Under the approved flexible quota policy, this pass found one ready distributed
fallback: [Peter Zeller's reliable-broadcast model](https://github.com/peterzeller/TLA-broadcast-algorithms/tree/78fc568257491910df9ad35909c989938b094f64).
It is based on the reliable-broadcast presentation in Cachin, Guerraoui, and
Rodrigues, has an Apache-2.0 license, includes operational prose and a committed
finite config, and checks type safety plus temporal agreement and validity.

Fresh TLC completed in 12 seconds with 367,204 generated states, 84,532 distinct
states, and depth 27. The run used the unchanged upstream model and config. It
disabled deadlock checking as required by the upstream TLA README for these
finite executions. It did not use random sampling or a varying graph.

Peter Zeller committed the complete model and config in 2020. The pinned 2022
commit adds the Apache-2.0 license without changing those files. Exact-path and
all-branch history contain no AI or bot markers. This is an independent
repository, not a copy of a TLA+ Examples task.

## Why no coordination candidate was accepted

- The Chandy-Lamport snapshot model has useful docs, a finite config, and good
  properties, but its repository has no license.
- The nano-o termination model is well documented and MIT licensed, but its
  committed TLC configs only check an intentionally failing reachability
  canary. Writing a new correctness config would break the source-ready rule.
- RabbitMQ Osiris has strong production evidence, but its exact checker exceeded
  120 seconds.
- The FORTE 2021 failure-detector artifact has no license.
- The nano-o vector-clock model has properties and a finite config, but no
  license or README.
- The elastickv HLC path contains explicit Claude, Codex, and Gemini history and
  was rejected before runtime.

Spire was also tested as a distributed fallback. Its fixed exhaustive safety
config exceeded 120 seconds. The optional random-sampling config was not used.

## Recommendation

Compare the reliable-broadcast model with the other ready candidates before
importing it. It can fill a distributed broadcast slot, but it must not be
labeled as an election, membership, clock, snapshot, failure-detector, or
termination task.

The full hashes, immutable links, runtime evidence, authorship checks, and
rejection codes are in
[`registry/github-audit-coordination-replacement-v2.yaml`](../../registry/github-audit-coordination-replacement-v2.yaml).
