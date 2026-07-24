# Natural-language formalization task

## Model

Model a repeating producer/consumer queue implemented as a doubly linked list
protected by one mutex. `Values`, `Producers`, and `Consumers` are finite sets,
and node ids range from 1 through `MaxNode`. `NoNode` is zero and `NoVal` is
outside `Values`.

## State

`nodes` is the allocated node set. `vals`, `next`, and `prev` are maps over
allocated nodes. `head` and `tail` are node ids or `NoNode`; traversal from
head toward older entries follows `prev`. `lock` is empty or contains its
owner. Public per-thread `op`, `arg`, `rval`, and `done` expose operations.
`pc`, `stack`, and locals `val`, `new_tail`, `empty`, and `old_head` represent
the interleaved procedure state.

Initially no nodes exist, head and tail are absent, the lock is free, and each
producer and consumer is ready to start its repeating operation.

## Shared-memory interaction

Every structural enqueue and dequeue mutation occurs while holding the same
lock. A dequeue that observes an empty queue releases the lock and retries.
Node allocation chooses any currently unused bounded id.

## Transitions

- Producer invocation chooses a value, publishes an `"enq"` call, and invokes
  enqueue. `E1` acquires the empty lock. `E2` allocates a new node whose
  backward link is the old tail. `E3` installs it as tail, also as head when
  previously empty, otherwise links the old tail forward to it. `E4` releases
  the lock and `E5` returns. Completion marks done and begins another enqueue.
- Consumer invocation publishes a `"deq"` call. `D1` starts or repeats the
  empty check; `D2` acquires the lock. If empty, `D3` and `D4` release and
  retry. Otherwise `D5` returns the head value, advances head through its
  backward link, and repairs tail or the new head's forward link. `D6` removes
  the old node, `D7` releases the lock, and `D8` returns. Completion marks done
  and begins another dequeue.

## Faults

There are no crashes, cancellation, allocation failure, or weak-memory
effects. Execution blocks if no free bounded node exists.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOk` and `NodesInv` check representation domains. `CS` says no two threads
occupy locked sections. `Data(head)` is the abstract FIFO sequence.
`Refinement` maps public operations and that sequence to the supplied
linearizable-queue specification.

## Observable Interface

Expose exactly:

- Constants: `Values`, `Producers`, `Consumers`, `MaxNode`,
  `defaultInitValue`
- Variables: `pc`, `nodes`, `vals`, `next`, `prev`, `head`, `tail`, `lock`,
  `op`, `arg`, `rval`, `done`, `stack`, `val`, `new_tail`, `empty`,
  `old_head`
- Actions: `E1(self)` through `E5(self)`, `enqueue(self)`, `D1(self)` through
  `D8(self)`, `dequeue(self)`, `enq(self)`, `enqdone(self)`, `deq(self)`,
  `deqdone(self)`, `Terminating`
- Operators: `AllPossibleNodes`, `NoNode`, `NoVal`, `Threads`, `ProcSet`,
  `Init`, `Next`, `Spec`, `TypeOk`, `NodesInv`, `CS`, `Data(n)`, `Refinement`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned
[linked-list locking queue model](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LLLQueue.tla),
[abstract queue dependency](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/LinearizableQueue.tla),
and [artifact README](https://github.com/lorin/tla-prophecy/blob/764fd974441d78594b86aaa32a6870eb58e0ca2c/README.md).
