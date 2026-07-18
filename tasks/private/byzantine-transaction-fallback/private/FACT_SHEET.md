# Fact sheet

## Protocol

A leaderless Byzantine transaction prepares at every shard, takes a one-round
fast outcome when possible, durably logs slow outcomes, and uses a
transaction-local fallback election to finish an equivocated or stalled
decision.

## Participants and failures

- finite transactions and shards;
- `5f+1` replicas per shard, at most `f` Byzantine;
- arbitrary faulty transaction owners;
- authenticated replies abstracted as counts;
- asynchronous safety and partial-synchrony liveness;
- at least one correct interested owner for recovery.

## Semantic discriminators

- distinct fast/slow commit and abort thresholds;
- at most `f` equivocated replies above the replica population;
- commit requires a threshold at every shard, abort at one shard;
- slow decisions require `n-f` durable logging replies;
- consistent recovery fast-forwards, divergence invokes fallback;
- election and adoption both require `n-f`;
- fallback cannot overturn an existing certificate;
- writeback to every shard precedes completion;
- fairness covers every progress stage.

## Finite abstraction

- small: two transaction identifiers, one shard, `f=1`, six replicas, two
  views, and one ever-started transaction;
- medium: the same thresholds over two shards;
- edge: one shard and three bounded views.

## Provenance

New oracle derived from the pinned MIT-licensed SOSP 2021 artifact and its
included paper. See `SOURCE_ANALYSIS.md` and `RATIONALE.md`.
