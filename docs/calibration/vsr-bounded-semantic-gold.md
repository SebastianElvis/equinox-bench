# VSR bounded semantic gold check

Date: 2026-07-20

The bounded bidirectional semantic evaluator was exercised in the
network-disabled `tla-agent-bench:semantic-current` image with TLA+ Tools
1.7.4 (`936a2620...e050e88`). The candidate was the pinned VSR oracle with
only its module name changed from `VSR` to `Solution`; no transition,
constant, variable, or operator was changed.

The upstream `VSR.cfg` scope did not exhaust within 120 seconds in either
direction. Each direction reached roughly 303,000 distinct states before its
timeout. The result was correctly reported as `semantic_pass: null`, not as a
semantic failure.

The curator-owned `semantic-small.cfg` reduces only finite constants:
two replicas, one client, one value, one timer-started view change, and no
empty restart. Under that scope both inclusion directions exhausted:

- oracle behavior in candidate: 176 generated / 76 distinct states, depth 14;
- candidate behavior in oracle: 176 generated / 76 distinct states, depth 14.

Both directions passed, so the prototype returned `semantic_pass: true` and
`official_pass: null`. This validates the real SANY/TLC wrapper path while
preserving the prototype's documented limitation: the result is a bounded
safety-equivalence diagnostic, not a complete benchmark verdict.
