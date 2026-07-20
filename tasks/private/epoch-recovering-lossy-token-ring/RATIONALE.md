# Epoch-recovering lossy token ring

## Summary

This task models distributed mutual exclusion by circulating one token around a
directed ring. Unlike the usual reliable abstraction, transfer is split into
send and delivery, an in-flight token can be lost, and a distinguished
coordinator may regenerate the token after a bounded detector reaches its
threshold. Regeneration advances a finite epoch. Loss is disabled in the final
epoch, making the stated liveness obligation satisfiable under the task's
fairness assumptions.

## Why selected

The task is an expert-designed **semantic variant**, not a paraphrase. It tests
whether an agent can preserve a subtle combination of:

- global uniqueness across local and in-flight token representations;
- explicit lossy asynchronous delivery;
- bounded loss detection and epoch-fenced regeneration;
- a one-cycle topology supplied as a constant; and
- strong-fair progress after finitely many permitted losses.

These distinctions expose common formalization errors such as regenerating
before the old token is known absent, dropping the final epoch forever,
allowing a critical holder to send, or omitting the fairness needed to get a
particular ring member served.

## Key semantic discriminators

- A token is represented in exactly one of three modes: local, in flight, or
  absent after loss.
- Sending and delivery are separate, while delivery and loss are competing
  actions on the sole message.
- Recovery is enabled only in an actually empty representation after a bounded
  timeout and must increment the epoch exactly once.
- The last epoch is loss-free, which is essential to unconditional waiting
  progress.
- Strong fairness is per destination, preventing repeated loss and circulation
  from starving one process forever.

## Provenance

This is a newly authored semantic variant of the reliable token-transfer
lineage. Its sources establish the baseline lineage and recovery motivation;
the prompt itself is the authoritative operational definition.

## References

- The reliable-token baseline is grounded in the official, MIT-licensed
  [TLA+ Examples repository](https://github.com/tlaplus/Examples), including
  its mutual-exclusion examples.
- Dijkstra's foundational self-stabilizing token-ring treatment motivates
  explicit recovery reasoning:
  [EWD426, Self-stabilizing systems in spite of distributed control](https://www.cs.utexas.edu/~EWD/transcriptions/EWD04xx/EWD426.html).
- The task's lossy delivery and finite epoch recovery are newly authored
  benchmark semantics; they are not claimed to be a transcription of
  Dijkstra's algorithm.

## Licensing

The prompt and newly authored oracle are CC BY 4.0. The cited TLA+ corpus is
MIT licensed.
