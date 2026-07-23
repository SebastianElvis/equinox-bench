# Broad-SANY adapter gaps: governance, SNS, CCF, and Dijkstra

Date: 2026-07-21

## Scope and result

These four frozen reports continue the deterministic broad-surface scan. Each
selected root is parser supported, imports a configuration, has no semantic
contract, passes the source-grounded `Init`/`Next` export preflight, and is the
first eligible root after the report's exact exclusion ledger. All four stop at
an evaluator-adapter boundary before semantic equivalence can be established:

- `dfinity-governance-ledger` exposes 57 finite configuration operators that
  the root-level override adapter has not declared.
- `dfinity-sns-governance-ledger` reaches SANY in both directions, where the
  wrappers report missing substitutions for inherited governance constants,
  including `Disburse_Neuron_Process_Ids`, `OP_QUERY_BALANCE`, and
  `Minting_Account_Id`.
- `ccf-abstract-consensus` preserves the configuration binding
  `Seq <- MCSeq`; both wrappers then report missing substitutions for
  `Terms`, `Servers`, and `StartTerm` in the inherited `abs` module.
- `dijkstra-mutex-four-processors` stops on the single undeclared root-level
  finite override `defaultInitValue`.

Every report is `diagnostic_only`, classifies its selected task as
`infrastructure_error`, and retains `official_pass: null`. These records are
adapter requirements, not benchmark or agent scores, and none is eligible for
semantic-gold promotion.

## Reproduction

The artifacts freeze source/config hashes, broad-selection evidence, the exact
ordered exclusion ledger, and diagnostic text. Validate them without rerunning
TLC:

```sh
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-governance-unbound-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-fifth1-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-ccf-unbound-v1.json --check
uv run python scripts/run_declared_surface_gold_probe.py --output registry/declared-surface-broad-empty-constant-unbound-v1.json --check
```
