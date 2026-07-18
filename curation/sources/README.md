# Pinned source checkouts

`tlaplus-examples/` is a local, ignored checkout of the MIT-licensed official
TLA+ Examples repository at
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. At that revision the
`specifications/` tree contains 108 top-level specification directories, 408
TLA+ modules, and 226 TLC configurations. All 30 development allocation paths
in `registry/dev-allocation.yaml` resolve in this checkout.

Recreate it with:

```sh
git clone --filter=blob:none https://github.com/tlaplus/Examples.git \
  curation/sources/tlaplus-examples
git -C curation/sources/tlaplus-examples checkout \
  47b0e2cc0268836b89f5ce451f38e5df5f1cf773
```

`raft-tla/` is a local, ignored checkout of Diego Ongaro's CC BY 4.0 Raft
specification at `6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd`.

```sh
git clone --filter=blob:none https://github.com/ongardie/raft.tla.git \
  curation/sources/raft-tla
git -C curation/sources/raft-tla checkout \
  6ecbdbcf1bcde2910367cdfd67f31b0bae447ddd
```

`mongoraftreconfig-zenodo/` archives Zenodo record 5715511, the CC BY 4.0
supplementary TLA+ artifact for the OPODIS 2021 logless-reconfiguration paper.
The archive `logless-reconfig-artifact.zip` has SHA-256
`efaba55ebfd19009f5e417754865c3db0dcb408fa8bf05a3a56a0354daa07396`
and the Zenodo-recorded MD5 `47f48c703bb45da87015ec2dcd439ebc`.
`record-5715511.json` freezes the corresponding license and file metadata.
