# etcd Raft model checking

## What it is

The etcd project's bounded Raft model-checking wrapper, including requests,
term limits, bootstrap configuration, and reconfiguration.

## Why it is chosen

It directly reflects a maintained production Raft implementation and includes
multiple upstream checking configurations.

## References

- [Executable root](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/MCetcdraft.tla)
- [Protocol module](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/etcdraft.tla)
- [Primary TLC configuration](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/MCetcdraft.cfg)
- [Pinned repository](https://github.com/etcd-io/raft/tree/26647d57a34382bc60457ad508cea835ed9b52da)
- [Pinned CommunityModules sources](https://github.com/tlaplus/CommunityModules/tree/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules)
- [Primary Apache-2.0 license](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/LICENSE)
- [CommunityModules MIT license](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/LICENSE)

The external closure is exactly `BagsExt`, `FiniteSetsExt`, `Folds`,
`Functions`, and `SequencesExt`; their source paths and hashes are recorded in
the manifest.

## Status

The importer copied both repositories byte-for-byte and SANY succeeds. TLC
reaches an evaluation error inside the pinned `BagsExt` implementation under
the primary configuration, so the package remains `imported` pending a
compatibility audit.
