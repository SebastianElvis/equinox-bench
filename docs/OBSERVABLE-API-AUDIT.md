# Observable API audit

Date: 2026-07-20

## Status

The former 54-task audit is retired. It included 30 benchmark-authored
transition systems that are no longer eligible under the artifact-only policy,
so its pass counts must not be interpreted as the current dataset status.

The working tree now contains six initially verified mechanical
artifact-derived packages:

- 3 public development packages;
- 3 private packages;
- 0 eligible `new_oracle` packages;
- 0 eligible curator-authored semantic variants.

[`SURVIVING-ARTIFACT-AUDIT.md`](SURVIVING-ARTIFACT-AUDIT.md) records the
file-level mapping that retained these six and rejected 18 misleadingly
artifact-labelled transcriptions. The six still require reproducible
source-hash and transform attestations before release.

## Replacement audit

The artifact-only audit records, for every surviving or newly imported task:

1. upstream repository URL and immutable commit;
2. root module and complete dependency closure;
3. file license and redistribution decision;
4. upstream and packaged SHA-256 digests;
5. declared mechanical transformations;
6. bounded upstream execution evidence;
7. wrapped execution and projected-trace parity;
8. prompt-to-prose source mapping;
9. public observable API completeness;
10. short what/why rationale with a direct reference.

After provenance passes, the existing `lint-contract` and evaluator-API checks
run unchanged. Current breadth-pass counts are maintained in
`registry/artifact-import-ledger.yaml`, not in this historical audit.
