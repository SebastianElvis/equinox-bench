# Contract Scaffolding Audit

## Purpose

This audit accelerates manual construction of semantic contracts for the 150-task
scored slate. It compares a narrow, reproducible surface:

1. the outer module name and top-level `CONSTANT(S)` and `VARIABLE(S)`
   declarations in each exact imported root; and
2. verbatim identifier mentions in the prompt's `Observable Interface` section.

The audit reads committed `HEAD` blobs rather than working-tree files. It is
therefore deterministic for a fixed commit and cannot silently include
uncommitted prompt or source edits.

This is a syntactic scaffolding audit. It does not inspect transition logic,
infer instance-expanded state, generate contracts or TLC configurations,
validate behavioral equivalence, or estimate task difficulty. In particular,
`high_confidence_declared_surface` means only that every parsed top-level
declaration is named in the prompt.

## Current Results

The registry was generated from the 150-task scored slate at the current
committed source-slate digest.

| Measure | Tasks |
|---|---:|
| Total scored tasks | 150 |
| Parser-supported roots and prompts | 147 |
| Parser-unsupported cases | 3 |
| Tasks with a committed semantic contract | 7 |
| Tasks still lacking a semantic contract | 143 |
| High-confidence surface candidates lacking a contract | 99 |

The full syntactic classification is:

| Classification | Tasks | Interpretation |
|---|---:|---|
| `high_confidence_declared_surface` | 103 | Every parsed root declaration is mentioned verbatim |
| `partial_declared_surface_mentions` | 17 | At least one, but not every, parsed declaration is mentioned |
| `no_declared_surface_mentions` | 12 | The root has declarations, but none is mentioned verbatim |
| `empty_top_level_surface` | 15 | The outer root declares no constants or variables |
| `unsupported_parser_case` | 3 | The deliberately narrow parser cannot safely classify the root |

Of the seven tasks with committed contracts, four are in the high-confidence
surface class, two are partial, and one has no exact declaration mentions.
Consequently, 99 of the 143 tasks without contracts are the first candidates
for manual contract-scaffolding review.

## Triage Policy

Curators should use the registry in this order:

1. Review the 99 high-confidence tasks without contracts. Copying names into a
   proposed contract is still subject to source-level semantic review.
2. Review the 17 partial and 12 no-mention tasks for deliberate prompt
   aggregation, aliases, or observable-interface omissions.
3. Analyze the 15 empty-surface roots manually. Many are wrapper or
   `INSTANCE`-based modules; this audit intentionally does not infer declarations
   from dependencies.
4. Handle the three unsupported roots explicitly:
   - `byzantine-paxos-consistency-proof` contains a numeric-leading declaration,
     `2avSent`;
   - `kafka-kraft-kip-996` has no recognized outer-module terminator; and
   - `two-phase-commit-btm` uses the numeric-leading module name
     `2PCwithBTM`.

These categories must not be converted automatically into claims of a valid
semantic contract, bounded configuration, or benchmark difficulty.

## Artifacts and Reproduction

- Machine-readable registry:
  `registry/contract-scaffolding-audit.yaml`
- Deterministic builder:
  `scripts/build_contract_scaffolding_audit.py`
- Regression tests:
  `tests/test_contract_scaffolding_audit.py`

Regenerate and verify the registry with:

```sh
uv run python scripts/build_contract_scaffolding_audit.py
uv run python scripts/build_contract_scaffolding_audit.py --check
uv run pytest tests/test_contract_scaffolding_audit.py
```

