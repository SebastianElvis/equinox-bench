# Source fact sheet

- Task: `dependency-sensitive-leaderless-commit`
- Lineage: Egalitarian Paxos / EPaxos
- Primary paper: https://doi.org/10.1145/2517349.2517350
- Author PDF: https://www.cs.cmu.edu/~dga/papers/epaxos-sosp2013.pdf
- Formal artifact: https://github.com/efficient/epaxos/blob/791b115669fca472d3136f6a2eda46c00b3f8251/tla%2B/EgalitarianPaxos.tla
- Artifact revision: `791b115669fca472d3136f6a2eda46c00b3f8251`
- Artifact license: Apache-2.0
- Artifact module SHA-256: `ab2b9a46c4bd76ec4c80230778e8a83796b421170a1b015da85f36aa304df6a4`
- Artifact license SHA-256: `c8e80286d1db532312e8d662a0945d6392299032567253617b827cf47bdd02c8`
- Examples index revision: `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`
- Archived paper SHA-256: `4c8a6c44e32ebcca5ed0b182af5ecb8e8b5a7f83d8a732d47869f7314847d0aa`

## System model

- Asynchronous point-to-point protocol; timing is represented by action
  interleaving rather than clocks.
- Crash-stop/unavailable replicas only; no Byzantine behavior.
- A strict responsive majority is required.
- No cryptographic assumptions or trusted setup.
- Commands owned by different replica instances may interfere and therefore
  require dependency ordering.

## Exact source mapping

| Benchmark action | Upstream operator |
|---|---|
| `Submit` | `Propose` plus `StartPhase1` |
| `ReceivePreAccept` | `Phase1Reply` |
| `FastCommit` | `Phase1Fast` |
| `EnterSlow` | `Phase1Slow` |
| `ReceiveAccept` | `Phase2Reply` |
| `SlowCommit` | `Phase2Finalize` |
| `Learn` | `Commit` |
| `StartRecovery` | `SendPrepare` |
| `ReplyPrepare` | `ReplyPrepare` |
| `FinishRecovery` | finite `PrepareFinalize` slice |

The task uses one instance per owner, finite commands, a Boolean all-distinct
conflict mode, and bounded ballots. It omits execution, try-pre-accept, and the
full recovery case analysis. It adds no new protocol phase or fault power.
Fairness is the explicit scheduler assumption needed to make the paper's
majority-availability claim checkable; it does not change transition behavior.

## Correctness caveat

The later paper “On the correctness of Egalitarian Paxos”
(https://arxiv.org/abs/1906.10917) reports problems in the original
specification and implementation. This benchmark does not reuse the disputed
unbounded recovery logic as an unquestioned oracle. Its bounded recovery slice
preserves a single stored command and re-collects dependency/sequence evidence
from a majority before resuming phase two; all retained behaviors are
exhaustively checked in the three finite configurations.
