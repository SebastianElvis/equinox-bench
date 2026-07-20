# Semantic-readiness evidence inventory

[`registry/semantic-readiness.yaml`](../registry/semantic-readiness.yaml)
classifies the exact 150-task scored slate using only evidence already
committed inside each breadth package. It is a prioritization inventory, not a
semantic admission list.

## Evidence boundary

The deterministic builder considers exactly five signals:

1. a manifest-declared imported oracle root with a tracked, hash-validated
   local file;
2. manifest-declared imported TLC configurations with tracked,
   hash-validated local files;
3. a tracked `observable-interface.yaml`;
4. a tracked `finite-evaluation-dossier.yaml`;
5. a tracked `semantic-contract.yaml`.

It does not inspect source size, prompt length, protocol reputation, or model
names. It does not run SANY, TLC, an agent, or a candidate/oracle comparison.
It never treats the presence of an invariant, a large module, or a
`prompt_ready` manifest as semantic readiness.

## Current result

| Evidence classification | Tasks | Meaning | Immediate blocker |
|---|---:|---|---|
| `contract_mapping_available` | 8 | Root, imported config, and semantic contract are present; supporting interface/dossier evidence may still be absent. | Audit and execute the contract; its presence is not proof that comparison is sound. |
| `bounded_config_available` | 127 | Root and at least one imported config are present. | Curate the observable interface, finite dossier, and semantic contract. |
| `oracle_only` | 15 | Only the imported root among the five evidence signals is present. | Obtain a source-grounded finite environment/configuration before the remaining contract work. |

Every scored task has an imported oracle root. Across the slate, 15 tasks lack
an imported configuration, 147 lack an observable interface, 147 lack a
finite evaluation dossier, and 142 lack a semantic contract. Six tasks also
carry the separate release blocker
`license_pending_private_calibration_only`.

## Early-evaluation priority

The evidence supports this order:

1. `abstract-thread-barrier`, `vsr-revisited`,
   `azure-bufferpool-wake-before-release-wedge`,
   `azure-cow-btree-crash-consistency`, `ccf-raft-model-checking`,
   `kame-chunk-allocation`,
   `vsr-view-change-assume-new-view-change`, and
   `vsr-view-change-incremental-resend` have contract mappings. Run
   deterministic semantic smoke comparisons, then audit whether each
   projection and candidate mapping is sufficient. The buffer-pool and two
   VSR-variant tasks' missing observable-interface and finite-dossier records
   remain explicit documentation blockers.
2. The 127 `bounded_config_available` tasks can be prioritized for
   interface/dossier curation by domain needs or actual agent diagnostics.
   This inventory intentionally does not rank them by source size.
3. Resolve the finite-environment blocker for the 15 `oracle_only` tasks:
   the six Alpha/Wildfire scopes, six CometBFT tasks, and three ZooKeeper
   tasks. A new environment is admissible only when source-grounded and must
   not invent protocol transitions.

The complete per-task evidence, blocker list, and next action are recorded in
the YAML registry.

## Deterministic regeneration

Run:

```text
uv run python scripts/build_semantic_readiness_inventory.py
uv run python scripts/build_semantic_readiness_inventory.py --check
```

The builder reads the scored slate and package evidence directly from Git
`HEAD` blobs. Untracked files and uncommitted edits to tracked files cannot
change the output. Tests compare the checked-in registry byte-for-byte with a
fresh in-memory build and assert the exact evidence-stage and blocker counts.
