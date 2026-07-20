# Protocol fact sheet

| Item | Frozen fact |
|---|---|
| Participants | At least one producer and one consumer; disjoint roles |
| Addressing | Sequence `s` uses cell `s % Size` |
| Claim order | One atomic global `nextSeq` |
| Ordinary store | Enqueued in exactly one producer FIFO |
| Release | FIFO head only; cell and publication marker become visible together |
| Acquire | Next per-consumer sequence only; marker and matching cell required |
| Reuse | Every consumer must have completed the sequence one ring behind |
| Faults | None; arbitrary pauses and delayed propagation only |
| Safety | Exact ordered multicast histories and coherent split phases/buffers |
| Liveness | Begun operations, buffers, and published prefixes progress under declared fairness |
| Scope | Bounded operational release/acquire abstraction, not full axiomatic C11 |
