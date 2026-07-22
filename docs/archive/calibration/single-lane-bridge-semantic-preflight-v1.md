# SingleLaneBridge semantic preflight v1

The exact TLA+ Examples Toolbox model uses generated finite-set operators for
right-moving cars, left-moving cars, bridge positions, and all positions. Two
of those sets contain quoted model values. The evaluator now recognizes those
values with a bounded lexical grammar, strips strings before dependency
analysis, and preserves the exact imported expressions; it still rejects
arbitrary TLA+ bodies.

## Result

Both bounded refinement directions exhaust successfully:

| Direction | Generated states | Distinct states | Depth | Duration |
|---|---:|---:|---:|---:|
| Oracle behavior in candidate | 23,786 | 3,605 | 29 | 1.22 s |
| Candidate behavior in oracle | 23,786 | 3,605 | 29 | 1.13 s |

The frozen report is
`registry/declared-surface-single-lane-bridge-string-set-v1.json`, SHA-256
`551a52f6dd2b9435f83aad0f87a8a05c4f9a55b262f642708c71dab12c39ecfb`.
The promoted observable state is exactly `Location` and
`WaitingBeforeBridge`. This is bounded semantic-contract evidence, not an
official benchmark pass.

## Source

- [Pinned Toolbox root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SingleLaneBridge/MC.tla)
- [Pinned protocol module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SingleLaneBridge/SingleLaneBridge.tla)
- [Pinned TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SingleLaneBridge/MC.cfg)
