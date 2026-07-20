# Curator fact sheet

- Source: von Geijer et al., PPoPP 2025, Algorithm 1 and Sections 3–5.
- Unit modeled: a two-choice d-CBO top-level queue over exact strict FIFO
  component queues.
- Atomicity: component enqueue and nonempty dequeue are atomic; top-level empty
  detection is split into collect and validation steps.
- Sampling: two choices with replacement, exposed as action parameters.
- Enqueue preference: minimum successful enqueue count.
- Dequeue preference: minimum successful nonempty dequeue count.
- Tie rule: either sampled minimum may be selected.
- Component rule: remove only the component FIFO head.
- Empty rule: a sampled miss starts a full collect; return empty only after all
  components were empty and every collected enqueue version remains unchanged.
- Scan order: this paper-derived finite variant specializes the paper's
  randomized bias-avoidance advice to a deterministic order beginning at
  component zero and increasing numerically in both passes.
- Rank: count older items that are live at the removal linearization point.
- Randomness: nondeterministic; no probabilistic claim is scored.
- Progress: no fairness or lock-freedom claim is scored in this bounded model.
- Excluded: approximate implementation counters, weak memory, counter
  wraparound, allocation reuse, internal LCRQ/WFQ/FAAArrayQueue steps, delay
  bounds, throughput, and BFS behavior.

## Independent review questions

1. Does every enqueue compare `enqCount`, not length or `deqCount`?
2. Does every initial dequeue compare `deqCount`, not length or `enqCount`?
3. Are ties nondeterministic while still restricted to sampled minima?
4. Can a legal positive-rank removal occur?
5. Does a sampled empty component lead to a double collect rather than an
   immediate empty return?
6. Does an enqueue-version change restart collection?
7. Does rank exactly count older items that are live at the removal
   linearization point?
8. Do both fallback passes start at zero and advance in exact numeric order?
