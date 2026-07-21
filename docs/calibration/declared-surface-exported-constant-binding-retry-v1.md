# Exported constant binding retry v1

This audit isolates four tracked broad-probe failures previously reported as
`ambiguous exported operator LHS`. In each selected configuration, an
unqualified `<-` assignment targets a symbol exported through the configured
root module's public `EXTENDS` closure. The adapter now distinguishes a unique
reachable constant declaration from an operator declaration and emits an
explicit `WITH Constant <- FiniteHelper` substitution in both semantic wrapper
instances. It still rejects duplicate declarations, constant/operator
collisions, variables, and unaudited helper dependencies.

The `paxos-model-checker` config also contains both the unqualified root binding
`Ballot <- MCBallot` and the qualified nested binding
`Ballot <-[Voting] MCBallot`. They are not competing assignments: immutable
source evidence resolves the latter to the unique
`V == INSTANCE Voting` line in `Paxos.tla`. The qualified assignment is
preserved while only the root assignment is rewritten.

## Results

All runs used the network-disabled `tla-agent-bench:semantic-current` image,
TLA+ Tools 1.7.4, 8 CPUs, 16 GB, and a 60-second per-direction bound.

| Task | Classification | Oracle to candidate | Candidate to oracle |
|---|---|---:|---:|
| `spanning-algorithm-checker` | pass | 209 generated, 16 distinct, depth 7 | 209 generated, 16 distinct, depth 7 |
| `readers-writers-lock` | pass | 81,201 generated, 21,527 distinct, depth 13 | 81,201 generated, 21,527 distinct, depth 13 |
| `practical-smr-multipaxos` | timeout | SANY clean; TLC timeout at 60 s | SANY clean; TLC timeout at 60 s |
| `paxos-model-checker` | pass | 107 generated, 25 distinct, depth 9 | 107 generated, 25 distinct, depth 9 |

The Multi-Paxos result is not promoted: both directions computed initial states
and began breadth-first exploration, but neither exhausted within the declared
bound. For Paxos, the adapter conservatively ignores only the suffix following
an inline TLA+ `\*` marker on a single finite-helper definition, records that
normalization in immutable evidence, and orders helper dependencies before
their consumers (`MCMaxBallot` before `MCBallot`).

The three passing reports are eligible for semantic-gold promotion. The
Multi-Paxos timeout remains diagnostic only.
