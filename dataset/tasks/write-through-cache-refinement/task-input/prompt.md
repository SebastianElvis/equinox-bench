# Natural-language formalization task

## Model

Model processes `Proc` issuing reads/writes over addresses `Adr` and values
`Val` through a write-through cache in front of internal memory. `QLen`
bounds the memory request queue. Supplied `Send` and `Reply` operators define
the external bus interface; `InitMemInt` supplies legal interface state.

## State

`memInt` is observable bus/internal-memory interface state. `wmem` is backing
memory. Per process `ctl` records ready/busy/waiting/done, `buf` stores the
current request/result, and `cache` is its partial cached address map.
`memQ` is the FIFO sequence of outstanding memory operations.

## Communication

`Req(p)` accepts a bus request into `buf`; `Rsp(p)` replies after completion.
Read misses enqueue memory reads. Writes update the local cache and enqueue a
backing-memory write. `MemQRd`/`MemQWr` consume only the queue head.

## Transitions

`RdMiss(p)` changes a busy uncached read into a waiting request and appends a
memory read if capacity allows. `DoRd(p)` completes a cached read.
`DoWr(p)` updates the cache, queues the write, and completes the process-side
request. Memory queue actions update backing memory or return a read value to
its waiting process. `Evict(p,a)` nondeterministically removes a cache line
except when it is needed by that process's waiting request. `Next` schedules
request/reply, cache, memory, and eviction actions.

## Faults

There are no faults or weak-memory effects. The request queue is FIFO and
bounded.

## Fairness

`Spec` retains the source fairness conditions for processing enabled memory
and process actions.

## Properties

`TypeInvariant` types all implementation state. `Coherence` requires cached
values to agree with backing memory in states where no earlier queued write
supersedes them. `M_ISpec` must refine the abstract `LM_Inner_ISpec` memory
interface under the supplied mapping.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Adr`, `InitMemInt`, `Proc`, `QLen`, `Reply`, `Send`, `Val`
- Variables: `buf`, `cache`, `ctl`, `memInt`, `memQ`, `wmem`
- Actions: none
- Operators: `Init`, `LM_Inner_Do(p)`, `LM_Inner_IInit`, `LM_Inner_INext`, `LM_Inner_ISpec`, `LM_Inner_Req(p)`, `LM_Inner_Rsp(p)`, `LM_Inner_TypeInvariant`, `MCInitMemInt`, `MCReply(p, d, oldMemInt, newMemInt)`, `MCSend(p, d, oldMemInt, newMemInt)`, `Next`, `obuf`, `octl`, `omem`

## Deliverables

Write executable `Solution.tla`, preserving queue ordering and refinement.
