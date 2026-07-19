# Rejected Raft mutation

## `count-stale-ack`

The proposed mutation removed `a.term = t` from the follower-acknowledgement
set used by `Commit`. It is not retained because the remaining guards make the
change behaviorally redundant in this model:

- an acknowledgement must match a recorded append request;
- that request's entry term must equal the leader log entry at the acknowledged
  index; and
- `Commit` requires the directly witnessed entry to have the leader's current
  term.

Consequently, a genuinely stale-term acknowledgement cannot witness direct
commitment of a current-term entry, while an older-term entry cannot itself be
the direct commit witness. A refreshed full evaluator run allowed this mutant;
the historical liveness-only rejection was therefore not accepted as a valid
machine distinction. The retained suite contains twelve non-equivalent
mutants, satisfying the task minimum.
