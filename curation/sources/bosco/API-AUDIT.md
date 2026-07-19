# Bosco observable-API audit

## Public representation contract

The public prompt and `task.yaml` now define every representation inspected or
constructed by the private evaluator:

| Observable | Exact public representation | Private use |
|---|---|---|
| `proposal` | Total function from `Node \ Faulty` to `Value` | Indexed for proposal values, correct-send authentication, fairness, and fallback retention |
| `phase` | Total function from `Node \ Faulty` to the quoted strings `"propose"`, `"collect"`, `"early"`, and `"fallback"` | Compared against all four strings in safety, reachability, traces, and temporal properties |
| `sentVotes` | Set of records with exactly `sender : Node` and `value : Value` | Membership-tested with exact two-field records |
| `receivedVotes` | Total function from `Node \ Faulty` to sets of the same exact records | Filtered by `.sender` and `.value`; exact records are constructed during replay |
| `result` | Total function from `Node \ Faulty` to `Value \cup {None}` | Compared with the supplied `None` model-value constant and proposal values |

The prompt explicitly distinguishes the supplied TLC model values from the
four quoted phase strings. It also publishes the exact record constructor
`[sender |-> s, value |-> v]`, so tuples, renamed fields, tagged records, or
additional fields are not silently rejected by an undisclosed convention.

## Wrapper construction audit

Every construction in `private/Check.tla` is covered by the public contract:

- `HiddenCorrect` uses the published domain `Node \ Faulty`.
- `HiddenVote` and `HiddenVoteOf` use exactly the published `sender` and
  `value` record fields and their published domains.
- `HiddenResponders` constructs the published two-field record and counts
  identities; `HiddenVotesFor` projects the published `.value` field.
- `NoByzantineEquivocation` projects the published `.sender` field.
- `HiddenSafety`, reachability predicates, and all temporal formulas use only
  the four published quoted phase strings and the published `None` constant.
- `Obs` follows the public variable order: `proposal`, `phase`, `sentVotes`,
  `receivedVotes`, `result`.
- The wrapper invokes only the four published action signatures:
  `SendVote(p)`, `ReceiveVote(receiver,sender,value)`,
  `EarlyDecide(p,value)`, and `EnterFallback(p,value)`.
- Generated trace monitors supply action arguments from the published
  constant domains. They do not construct any additional unpublished
  observable representation.

The hidden evaluator therefore depends on no unpublished tuple order, record
field, message tag, phase literal, sentinel, or auxiliary operator.
