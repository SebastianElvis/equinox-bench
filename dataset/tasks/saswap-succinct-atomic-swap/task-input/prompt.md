# Natural-language formalization task

## Model

Specify a two-party atomic swap between Alice and Bob. Alice starts with asset
A and Bob starts with asset B. One side uses a UTXO-style transaction graph.
The other side does not need a transaction timelock feature.

The model has a single abstract miner and a sequence of confirmed blocks. It
does not model forks, chain reorganization, fees, or mempool priority. Treat one
model block as the chosen confirmation-safety interval.

The parameters control the number of blocks per day, the maximum number of
days that an enabled transaction may stall, whether a participant may send a
transaction directly to the miner, and whether participants may act
irrationally.

## State

Track:

- `V1`, the sequence of confirmed blocks; each block is a set of transaction
  records;
- `V3`, the set of transaction records selected for the next block;
- `V2`, the public mempool, a set of transaction records;
- `V5`, the set of published or directly shared transaction records; their
  signatures and secrets are the learned knowledge;
- `V6`, a function from `"Alice"` and `"Bob"` to the set of signatures or
  secrets that each participant currently knows; and
- `V4`, a sequence of sets of transaction records, one entry for each block
  height. Its entry at position h + 1 holds the transactions that first became
  enabled while h blocks were confirmed.

A transaction is a record with five fields:

- `"id"`: its identity, a string;
- `"ss"`: its set of supplied signatures or secrets;
- `"by"`: its sender, `"Alice"` or `"Bob"`;
- `"to"`: its destination, `"Contract"` for a contract-stage transaction or
  the paid participant for a terminal spend; and
- `"via"`: its origin, `"mempool"`, `"miner"`, `"fee-bump"`, or `"direct"`
  for direct information sharing. Records in `V4` use `"enabled"`.

The signatures and secrets are `"sigAlice"`, `"sigBob"`, `"secretAlice"`, and
`"secretBob"`. Alice knows `"sigAlice"` and `"secretAlice"` initially. Bob
knows `"sigBob"` and `"secretBob"` initially.

The contract transaction graph has fifteen transactions. Each transaction has
at most one parent. A contract transaction pays to `"Contract"`. A terminal
transaction pays to a participant. The column "Needs" gives the full set of
signatures and secrets that the transaction requires. Every record in `V1`,
`V2`, `V3`, and `V4` carries exactly this full set in `"ss"`.

| Transaction | Parent | Needs | Pays to | Timelock |
|---|---|---|---|---|
| `"tx_lock_A"` | none | `"sigAlice"` | `"Contract"` | none |
| `"tx_lock_B"` | none | `"sigBob"` | `"Contract"` | none |
| `"tx_success"` | `"tx_lock_A"` | `"sigAlice"`, `"sigBob"`, `"secretBob"` | `"Contract"` | none |
| `"tx_refund_1"` | `"tx_lock_A"` | `"sigAlice"`, `"sigBob"`, `"secretAlice"` | `"Contract"` | absolute, `K + 1` days |
| `"tx_revoke"` | `"tx_lock_A"` | `"sigAlice"`, `"sigBob"` | `"Contract"` | absolute, `K + 2` days |
| `"tx_refund_2"` | `"tx_revoke"` | `"sigAlice"`, `"sigBob"`, `"secretAlice"` | `"Contract"` | relative, 1 day |
| `"tx_timeout"` | `"tx_revoke"` | `"sigAlice"`, `"sigBob"` | `"Contract"` | relative, 2 days |
| `"tx_spend_A"` | `"tx_lock_A"` | `"sigAlice"`, `"sigBob"` | Alice or Bob | none |
| `"tx_spend_B"` | `"tx_lock_B"` | `"secretAlice"`, `"secretBob"` | Alice or Bob | none |
| `"tx_spend_success"` | `"tx_success"` | `"sigBob"` | Bob | none |
| `"tx_spend_refund_1_bob"` | `"tx_refund_1"` | `"sigAlice"`, `"sigBob"` | Bob | none |
| `"tx_spend_refund_1_alice"` | `"tx_refund_1"` | `"sigAlice"` | Alice | relative, 1 day |
| `"tx_spend_revoke"` | `"tx_revoke"` | `"sigAlice"`, `"sigBob"` | Alice or Bob | none |
| `"tx_spend_refund_2"` | `"tx_refund_2"` | `"sigAlice"` | Alice | none |
| `"tx_spend_timeout"` | `"tx_timeout"` | `"sigBob"` | Bob | none |

The value `K` is `2` when `BLOCKS_PER_DAY` is `1`, `1` when it is `2`, and
`0` otherwise. The items in the "Needs" column are the strings with those
names, such as `"sigAlice"`. The B spend needs both secrets. It can pay either
participant.

Use these derived terms. Each term uses the current state.

- The confirmed ids are the ids of the records in all blocks of `V1`. The
  confirmation height of a confirmed id is the position of its block in `V1`.
- The sent ids are the confirmed ids plus the ids of the records in `V2`.
- The siblings of a transaction are the transactions with the same parent,
  including the transaction itself. A transaction without a parent has only
  itself as a sibling. Two different siblings conflict.
- The unlock height of a transaction is `0` without a timelock. For an
  absolute timelock of `d` days, it is `d * BLOCKS_PER_DAY`. For a relative
  timelock of `d` days, it is the confirmation height of the parent plus
  `d * BLOCKS_PER_DAY` when the parent is confirmed. Otherwise, it is an
  unreachable height larger than every reachable block count.
- The hard deadline of a transaction is the lowest unlock height among its
  other siblings that is higher than its own unlock height. If no such sibling
  exists, the hard deadline is the unreachable height.
- A transaction is invalidated when a different sibling of it is confirmed,
  or when it descends from such a transaction. The remaining transactions are
  all transactions that are neither confirmed nor invalidated.
- The available items for a transaction id, a sender, and a destination are
  the union of three sets: every secret in the `"ss"` of any record in `V5`,
  the `"ss"` of every record in `V5` with the same id and destination, and the
  set of the sender in `V6`.
- A record is spendable against a set `S` of ids when no sibling of it is in
  `S` (the transaction itself counts as a sibling), its parent is in `S` (if it has a
  parent), its `"ss"` is a subset of its available items, and the number of
  blocks in `V1` is at least its unlock height.

## Communication

The protocol has four phases. Exactly one phase holds in every state.

- Phase 3 holds when `"tx_lock_B"` is confirmed.
- Phase 2 holds when `"tx_lock_A"` is confirmed and phase 3 does not hold.
- Phase 1 holds when phase 2 and phase 3 do not hold and `V5` has these
  records: for each of `"tx_revoke"` and `"tx_timeout"`, a record with that id
  whose `"ss"` contains `"sigAlice"`; and for each of `"tx_refund_1"`,
  `"tx_revoke"`, `"tx_refund_2"`, and `"tx_timeout"`, a record with that id
  whose `"ss"` contains `"sigBob"`.
- Phase 0 holds otherwise.

A participant shares a set of transaction ids directly as follows. For each
id, it adds to `V5` the record with that id, `"by"` equal to the participant,
`"via"` equal to `"direct"`, and `"to"` equal to `"Contract"`. The `"ss"` of
that record is the part of the "Needs" set that the participant holds in
`V6`, without any secret. A share step is enabled only when it changes `V5`.

When a step publishes records into `V5`, it adds them with one change: a
`"tx_spend_B"` record enters `V5` with an empty `"ss"`. The B spend uses its
secrets as signing keys and does not reveal them.

A participant sends a transaction as follows. The record is
`[id |-> i, ss |-> N, by |-> p, to |-> t, via |-> v]`, where `N` is the full
"Needs" set of `i` and `p` is the sender. The destination `t` is
`"Contract"` for a contract transaction. For a terminal transaction, `t` is
the sender, and the sender can send it only when the sender is one of its
payees.

- A mempool send uses `v` equal to `"mempool"`. It requires the record to be
  spendable against the sent ids and the block count to be lower than the hard
  deadline of `i`. It adds the record to `V2` and publishes it into `V5`. It
  does not change `V3`.
- A miner send is possible only when `STEALTHY_SEND_POSSIBLE` holds. It uses
  `v` equal to `"miner"`. It requires the record to be spendable against the
  confirmed ids plus the ids in `V3`. It adds the record to `V3` and does not
  change `V2` or `V5`.

A participant sends from a set of candidate ids with this priority. If
`PARTICIPANTS_IRRATIONAL` holds, it may send any candidate. Otherwise, if it
can send some terminal candidate, it must send a terminal candidate.
Otherwise, it sends a contract candidate.

## Transitions

Every step leaves `V1` unchanged unless it is a mining step. A participant
step leaves `V6` unchanged unless it states otherwise.

Alice can take these steps:

- In phase 0, Alice shares `"tx_revoke"` and `"tx_timeout"`.
- In phase 1, Alice sends from the candidates `{"tx_lock_A"}`.
- In phase 2, Alice sends from the remaining transactions that are safe for
  her.
- In phase 3, Alice can take one of three steps. First, if `"secretBob"` is in
  her `V6` set, `"sigAlice"` is not in Bob's `V6` set, and it is not too late
  to share, she adds `"sigAlice"` to Bob's `V6` set. Second, if
  `"tx_refund_1"` is not sent and it is not too late to share, she shares
  `"tx_success"`. Third, she sends from the remaining transactions that are
  safe for her.

A transaction is safe for Alice when `PARTICIPANTS_IRRATIONAL` holds. Otherwise,
`"tx_refund_1"` is safe only when no record in `V5` has the id
`"tx_success"`. Any other transaction that needs `"secretAlice"` is safe only
when `"secretBob"` is not in her `V6` set or the transaction is
`"tx_spend_B"`. All other transactions are safe.

It is too late to share when the block count is at least the hard deadline of
`"tx_success"`.

Bob can take these steps:

- In phase 0, Bob shares `"tx_refund_1"`, `"tx_revoke"`, `"tx_refund_2"`, and
  `"tx_timeout"`.
- In phase 1, Bob takes a waiting step. It leaves `V2`, `V3`, `V5`, and `V6`
  unchanged. Only the update of `V4` below can change the state.
- In phase 2, Bob sends from the candidates `{"tx_lock_B"}`.
- In phase 3, Bob can take one of two steps. First, let `X` be the available
  items for `"tx_success"`, Bob, and `"Contract"`. If `"sigAlice"` is in `X`,
  `"secretAlice"` is not in `X`, `"secretBob"` is not in Alice's `V6` set,
  and it is not too late to share, he adds `"secretBob"` to Alice's `V6` set.
  Second, he sends from all remaining transactions.

The miner and the monitor take the remaining steps. The monitor is required
when `V2` has a record whose hard deadline equals the block count plus one
and whose id is not in `V3`. When the monitor is required, only the monitor
step is possible in place of a miner step. Otherwise, only the miner steps
are possible.

- The monitor step picks one record `r` in `V2` whose hard deadline equals the
  block count plus one. The pick is one fixed deterministic choice. The bump
  set is `r` plus the record of its parent in `V2`, if that parent id is not
  in `V3`. The step removes from `V3` every record whose id, or the id of one
  of its ancestors, is a sibling of a transaction in the bump set. It then adds each
  bump-set record to `V3` with `"via"` changed to `"fee-bump"`. It changes
  only `V3`.
- The include step moves no record out of `V2`. It adds one record of `V2` to
  `V3` when no sibling of the record (including itself) is confirmed or in
  `V3`, and its parent, if any, is confirmed or in `V3`.
- The mine step appends `V3` as a new block to `V1` when `V3` is not empty.
  In the same step, it removes from `V2` every record whose id, or the id of
  one of its ancestors, is a sibling of a transaction in `V3`. It sets `V3` to the empty
  set. It publishes into `V5` the records of `V3` that are not in `V2`.
- When `V3` is empty, the mine step appends an empty block instead. It
  changes only `V1`. It is enabled only when `"tx_lock_A"` is confirmed and
  the block count plus one is less than the largest soft deadline of the
  remaining transactions. It is disabled when no transaction remains.

The soft deadline of a transaction is its hard deadline when the hard deadline
is reachable. Otherwise, if `V4` already records the transaction, it is the
position of the first `V4` entry that records it plus
`MAX_DAYS_STALLING * BLOCKS_PER_DAY`. Otherwise, if its unlock height is
reachable, it is that height plus `MAX_DAYS_STALLING * BLOCKS_PER_DAY`.
Otherwise, it is `0`.

Every participant, monitor, and miner step also updates `V4` in the same
step. The update uses the state before the step. Let `h` be the block count.
The new records are, for each participant `p`, each remaining transaction
`i`, and each payee `t` of `i` (`"Contract"` for a contract transaction), the
record `[id |-> i, ss |-> N, by |-> p, to |-> t, via |-> "enabled"]`. Keep a
new record only when no record in `V4` has id `i` and the record is
spendable against the confirmed ids. If `V4` has fewer than `h + 1` entries,
the update appends the set of new records as entry `h + 1`. Otherwise, it
adds the new records to entry `h + 1`.

## Initial state and termination

Start with no blocks, no pending block, an empty mempool, and no shared
knowledge. `V1` and `V4` are empty sequences. `V2`, `V3`, and `V5` are empty
sets. Alice initially knows her signature and secret. Bob initially knows his
signature and secret.

The contract finishes in one of four ways. A participant has custody from a
transaction when a confirmed record of that transaction pays the participant.

- Success: Alice has custody from `"tx_spend_B"`, and Bob has custody from
  `"tx_spend_A"`, `"tx_spend_success"`, `"tx_spend_timeout"`, or
  `"tx_spend_revoke"`. With irrational participants, Bob's custody from
  `"tx_spend_refund_1_bob"` also counts.
- Abort: Alice has custody from `"tx_spend_A"`, `"tx_spend_refund_1_alice"`,
  or `"tx_spend_refund_2"`, and either Bob has custody from `"tx_spend_B"` or
  `"tx_lock_B"` is not sent.
- Timeout: `"tx_spend_timeout"` is confirmed, `"secretBob"` is not in Alice's
  `V6` set, and no record in `V5` has `"secretBob"` in its `"ss"`.
- Unnatural loss, only with irrational participants: Bob has custody from
  both `"tx_spend_B"` and `"tx_spend_refund_1_bob"`, or Alice has custody from
  `"tx_spend_B"` and from `"tx_spend_refund_1_alice"` or
  `"tx_spend_refund_2"`.

`Next` is the disjunction of two steps. The first step is a participant,
monitor, or miner step together with the `V4` update. The second step is
enabled when the contract is finished, and it changes no variable. A finished
contract does not disable the first step.

## Faults

The model does not include crashes, chain forks, or message loss. The modeled
adversarial choices are participant delay up to the stalling bound,
out-of-order publication of otherwise enabled transactions, direct delivery
to the miner when enabled, and unsafe actions by irrational participants.

## Fairness

Weak fairness applies to the combined next-step relation, so an enabled
unfinished contract cannot be ignored forever.

## Properties

Check that exactly one phase is active. For rational participants, both secrets
are never available at the same time, no unexpected first-refund payment to Bob
is sent, and one participant never receives both assets. Conflicting
transactions must not coexist in confirmed or next-block state, or in
confirmed and mempool state. Every sent transaction must satisfy its absolute
or relative timelock. Abort, timeout, and success states must have the expected
remaining transactions. Every fair behavior must eventually reach a finished
outcome. `O1` and `O2` are both `1`. `O3` and `O4` are both false.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `BLOCKS_PER_DAY`, `MAX_DAYS_STALLING`, `PARTICIPANTS_IRRATIONAL`, `STEALTHY_SEND_POSSIBLE`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
