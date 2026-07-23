# peter-zeller-reliable-broadcast

## What it is

This is an executable reliable-broadcast model built from client requests,
best-effort broadcast, explicit network bags, delivery, and rebroadcast.

## Why it is chosen

The model combines layered communication, faulty endpoints, weak fairness,
safety, agreement, and validity. Its exact two-process, two-message model has
84,532 distinct states and completes in 12 seconds. The human-authored model
predates current coding agents. We add no protocol behavior or finite scope.

## References

- [Pinned licensed repository](https://github.com/peterzeller/TLA-broadcast-algorithms/tree/78fc568257491910df9ad35909c989938b094f64)
- [Executable model](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/reliable_broadcast.tla)
- [TLC configuration](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/temporary.cfg)
- [Protocol notes](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/tla/readme.md)
- [Apache-2.0 license](https://github.com/peterzeller/TLA-broadcast-algorithms/blob/78fc568257491910df9ad35909c989938b094f64/LICENSE)

The source and config were committed by Peter Zeller in 2020. The pinned 2022
commit only adds the license. Imported upstream files are byte-for-byte copies.
