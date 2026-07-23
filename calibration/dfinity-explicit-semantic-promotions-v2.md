# DFINITY lease and SNS-swap semantic promotions

Two source-backed tasks were selected explicitly after their natural-language
interfaces were aligned with every top-level upstream constant. The first
identity run exposed an incomplete imported module closure: both packages
lacked `tla/ledger-archive/Functions.tla`. Report
`registry/declared-surface-explicit-dfinity-two-v1.json` freezes that
SANY-only infrastructure failure at SHA-256
`6c829ae81d4bc5a0b4eeb23408332cb437f3e0ceb5ea5dfc2b9c174052d3d481`.

The missing module was recovered from the same pinned DFINITY commit. Its
SHA-256 is
`f011ab68a14e2c7f5af19c69a7d9005a4dbb8b953653c9d10c590c28b4837c20`.
No protocol transition or finite assignment was authored locally.

The repaired report is
`registry/declared-surface-explicit-dfinity-two-v2.json`, SHA-256
`75f4168d9c5f2a8d91209cce4d7097decfcedcf9ecdf6d624fdcd7e92aa1e5c4`.
Both directions use a reversible header-only identity candidate, the exact
imported configuration's constant block, the pinned semantic image, no
network, and one sequential worker.

| Task | Generated | Distinct | Depth | Candidate→oracle | Oracle→candidate |
|---|---:|---:|---:|---:|---:|
| `dfinity-file-based-lease` | 343,211 | 49,030 | 19 | 2.272 s | 2.388 s |
| `dfinity-sns-swap` | 1,544,728 | 180,369 | 41 | 13.318 s | 13.307 s |

Both tasks pass bidirectionally and are promoted using their exact source
declarations and imported finite scopes. This establishes bounded identity
controls only; it is not an unbounded equivalence proof or an official agent
score.

