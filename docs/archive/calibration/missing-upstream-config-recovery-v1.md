# Missing upstream finite-configuration recovery audit

This audit closes the source search for the 15 scored tasks classified as
`blocked_missing_upstream_config` in
`registry/next-semantic-binding-audit.yaml`.

The search was restricted to each task's immutable upstream commit tree or
archive. It recovered four source-authored Apalache model-checker modules and
one ZooKeeper Toolbox assignment documented by upstream. Ten tasks have no
matching complete finite artifact. No benchmark constant values or transition
systems were created.

## Result

- 15 tasks audited.
- 5 now have exact finite-evaluation evidence.
- 10 have a frozen negative or semantic-mismatch finding.
- 3 recovered model modules pass pinned SANY.
- 2 SANY-clean wrappers were tried with TLC; both fail before state generation
  because the source initializes functions over the unbounded `Int` set.
- 0 tasks were promoted to semantic gold from this batch.

The machine-readable record is
[`registry/missing-upstream-config-recovery-v1.yaml`](../../registry/missing-upstream-config-recovery-v1.yaml).
It records immutable links, hashes, tree identities, source scopes, and the
reason each remaining task cannot be used directly by the TLC scorer.

The key methodological distinction is that a nearby finite model is accepted
only when it configures the task's actual oracle. For example, CometBFT's
`MC_5_3.tla` is not attached to the light-client-attacks task because it
instantiates the attacker-isolation transition system, whereas that task asks
for the pure verification API.

