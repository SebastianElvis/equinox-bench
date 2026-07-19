# Task-owned source audit

This task adopts the audited dossier at
`curation/sources/eemarq-opodis-2022/SOURCE-AUDIT.md`.

The semantics freeze uses Algorithm 1 lines 11–16 and 55–70, Algorithm 2,
and Section 3.3. In particular:

- insertion and successful trim publish nodes whose timestamps may be
  installed by another thread;
- the `getTS()` read preceding the successful timestamp installation is the
  corresponding update linearization point;
- marking identifies the remover but does not remove the key;
- trim replaces the first unmarked successor and sets the copy's immutable
  prior pointer to the first victim;
- a query snapshots by fetch-and-increment of the timestamp clock, follows
  current next links, and follows prior links while a successor is too new;
- next dereference requires successor birth no greater than pointer version;
  prior dereference requires target birth no greater than source birth;
- failed validation rolls back to operation start, except that a remover has
  a checkpoint immediately after its successful mark;
- reuse advances the birth epoch and keeps timestamp and reclamation clocks
  separate.

## Starvation audit

The paper explicitly presents the range timestamp refresh as reducing the
probability of repeated rollback after reuse. It is not a deterministic
starvation-freedom theorem. TLC reproduced a loop with a timestamp-4 trim copy,
a reused prior address, and a range repeatedly refreshed to timestamp 3.
Accordingly this task is safety-only; the loop is retained as non-vacuity
evidence rather than suppressed by invented fairness.
