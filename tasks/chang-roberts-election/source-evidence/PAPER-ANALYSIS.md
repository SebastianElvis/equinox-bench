# Chang–Roberts paper analysis

## Model and algorithm

The paper studies decentralized extrema finding in a directed ring. Processes
have distinct identifiers and communicate around the ring. A participating
process injects its own identifier; identifiers circulate and are compared
locally. A process forwards a more competitive identifier and withdraws when
it encounters one; receiving one's own surviving identifier establishes the
extremum.

The primary paper uses the maximum convention. The selected official TLA+
artifact is its minimum-order dual and additionally makes the asynchronous
operational details precise: set-valued incoming channels, a one-time startup
program counter, nondeterministic participation, and per-process weak fairness.

## Claims relevant to the benchmark

- At most one identifier can complete the ring as the surviving extremum.
- A declared winner must have initiated.
- Every other initiator is defeated by the winning extremum.
- If at least one node initiates and enabled process activity is weakly fair,
  some node eventually wins.

The benchmark checks the minimum-order versions of these claims because that is
the behavior of the pinned executable source.

## Complexity

The classic algorithm has quadratic worst-case message complexity on a ring:
an identifier may travel across many successors before being extinguished.
Complexity is background motivation only; v1 scores behavioral correctness,
not asymptotic performance.

## Formalization risks

- Reversing `<` to `>` silently changes the selected extremum.
- Treating channels as FIFO sequences instead of unordered sets overconstrains
  scheduling.
- Failing to forward at a lost node can strand the minimum identifier.
- Failing to remove the handled message permits duplicate handling.
- Omitting per-node fairness makes the progress theorem false.
- Stating unconditional progress mishandles the all-non-initiator initial state.

## Reference

Chang, E. J. H. and Roberts, R. (1979). “An Improved Algorithm for
Decentralized Extrema-Finding in Circular Configurations of Processes.”
*Communications of the ACM*, 22(5), 281–283.
<https://doi.org/10.1145/359104.359108>.
