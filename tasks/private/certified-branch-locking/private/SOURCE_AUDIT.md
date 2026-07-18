# Source and license audit

## Identity

- Paper: Maofan Yin, Dahlia Malkhi, Michael K. Reiter, Guy Golan Gueta, and
  Ittai Abraham, “HotStuff: BFT Consensus with Linearity and Responsiveness,”
  PODC 2019.
- DOI: <https://doi.org/10.1145/3293611.3331591>
- arXiv: <https://arxiv.org/abs/1803.05069>
- Artifact: <https://github.com/leandernikolaus/hotstuff-ivy>
- Pinned commit:
  <https://github.com/leandernikolaus/hotstuff-ivy/tree/21ef22e655338d70936807ea8689971e78888402>
- Artifact license: MIT, archived verbatim as `source/hotstuff-ivy/LICENSE`.

## Archived hashes

| File | SHA-256 |
|---|---|
| `hotstuff-ivy/LICENSE` | `6ee9873c572aa3d50ea39bc160d1c5b755932b4541d2054c1ef6c03a423d1506` |
| `hotstuff-ivy/README.md` | `0939fc1e79fcf0df5c615359b967756497cfa0430ee9e6dede46ace7fe0267d3` |
| `hotstuff-ivy/Tree.tla` | `4fd82cf90f08ee8cca3f7ed171a5a1cbcded6c643d44893cf96bfdb7ae6e4fd1` |
| `hotstuff-ivy/hotstuff.tla` | `8215cbc2d98217cf8a3f945d9aae948518ca2b0ddc7a4496dc1ac0adb5d9886a` |
| `paper/2019-hotstuff-podc.pdf` | `e7a52b76977841c5adabe0b4e4c5dc41da6a00c45eb78a0981971185fc0e1f13` |

## Admission result

The pinned artifact is a TLAPS proof development. With the benchmark's stable
TLA+ Tools 1.7.4 jar, SANY parses the local `hotstuff.tla` until resolving its
external `TLAPS.tla` import, which is not bundled in that jar. Direct source
admission is therefore classified as “requires the upstream TLAPS proof
library,” not as an artifact syntax failure.

The benchmark oracle is a separately executable faithful finite abstraction.
It SANY-parses with only `Integers`, `Naturals`, and `FiniteSets`; networkless
TLC exhausts the edge, small, and medium scopes. The oracle is not represented
as a byte-for-byte translation of the full paper protocol.

## Redistribution boundary

The MIT grant covers the archived artifact source files. The paper PDF is
archived solely as scholarly related work and retains its publisher/authors'
terms; the adjacent rights note does not claim that the artifact's MIT license
applies to the paper.
