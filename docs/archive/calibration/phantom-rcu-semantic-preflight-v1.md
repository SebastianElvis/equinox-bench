# Phantom RCU semantic preflight v1

The exact upstream PlusCal/TLA+ artifact and its pinned model-checking
configuration were checked bidirectionally before promotion. The source
declares `Sections`, `Threads`, and `Operations` both before the PlusCal
algorithm and in its generated translation; SANY accepts those same-module
redeclarations. The evaluator therefore records both declaration sites while
continuing to reject ambiguous cross-module declarations.

## Result

Both projected-behavior directions exhaust successfully:

| Direction | Generated states | Distinct states | Depth | Duration |
|---|---:|---:|---:|---:|
| Oracle behavior in candidate | 1,369,630 | 311,988 | 56 | 12.67 s |
| Candidate behavior in oracle | 1,369,630 | 311,988 | 56 | 12.98 s |

The frozen evidence is
`registry/declared-surface-phantom-rcu-pluscal-v1.json`, whose SHA-256 is
`4c0eeefa986cdaca0a59ecfaeb5b3b879eaaac1a275f2ca912065e41166c243c`.
It promotes the exact source variables `Sections`, `Threads`, `Operations`,
`pc`, and `ThreadOperationId`, with `SectionCount = 2`,
`OperationCount = 2`, and `ThreadCount = 2`.

This establishes a bounded semantic contract, not an official benchmark
pass. Hidden traces, mutants, property gates, and robustness scopes remain
separate requirements.

## Source

- [Pinned executable root](https://github.com/JoshuaRowePhantom/Phantom.Coroutines/blob/d2cb5da4abd55d360c619928fd5704bf74ca3325/Tla/ReadCopyUpdate/MCReadCopyUpdate_MemorySafety.tla)
- [Pinned translated PlusCal module](https://github.com/JoshuaRowePhantom/Phantom.Coroutines/blob/d2cb5da4abd55d360c619928fd5704bf74ca3325/Tla/ReadCopyUpdate/ReadCopyUpdate_MemorySafety.tla)
- [Pinned model-checking configuration](https://github.com/JoshuaRowePhantom/Phantom.Coroutines/blob/d2cb5da4abd55d360c619928fd5704bf74ca3325/Tla/ReadCopyUpdate/MCReadCopyUpdate_MemorySafety.cfg)
