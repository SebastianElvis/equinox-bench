# Natural-language formalization task

## Model

Model an Internet Computer ledger with concurrent send calls and an ordered
sequence of finite-capacity archive nodes. Parameters cover accounts, minting,
fees, transaction timing and deduplication, account limits, and archive
threshold, chunk size, and capacity.

## State

The ledger holds balances, a deduplication index by transaction height, the
local blockchain suffix, last hash, logical time, and an archive guard.
Record ledger-to-archive requests and replies, the last archive node, every
archive node's stored blocks, process locations, and per-send local state for
the suffix being archived and chunks already sent.

Initially every account has `INITIAL_BALANCE`, histories and channels are
empty, time is zero, the archive guard is free, and archive nodes are empty.

## Communication

Ledger send operations are atomic with respect to balances and append a
hash-linked transaction block. Archiving uses asynchronous capacity queries
and append-block messages. Blocks are transferred in bounded chunks, without
reordering, to the current node or a newly created successor.

## Transitions

- A send validates amount, fee, burn minimum, timestamp freshness/future
  drift, and duplicate identity. It performs mint, burn, or transfer, updates
  time and balances, culls low-balance accounts if required, and appends one
  hash-linked block.
- When the local chain exceeds `ARCHIVE_THRESHOLD`, one sender acquires
  `archive_guard`, selects `NUM_BLOCKS_TO_ARCHIVE` oldest blocks, queries
  capacity, and creates a new archive node when necessary.
- The ledger sends chunks no larger than `ARCHIVE_CHUNK_SIZE`; the archive
  appends them only when capacity permits and replies.
- After all chosen blocks are acknowledged, the ledger purges exactly that
  prefix, releases the guard, and completes the send.
- Archive-node loops independently process capacity and append requests.

## Faults

Messages may be delayed and concurrent sends may race for the archive guard.
No canister crash, message loss, or Byzantine behavior is modeled.

## Fairness

`Spec` is the stuttering closure of `Init` and `Next`. Expose `Termination` as
the eventual completion condition; do not bake extra fairness into `Spec`.

## Properties

Archive nodes never exceed capacity; total non-minting balance is conserved
modulo the modeled fee/burn/mint rules; transactions are not duplicated;
non-minting account count stays limited; and the concatenation of archived
nodes and local suffix remains one hash chain. `Full_Invariant` combines the
source's transition invariants.

## Observable Interface

- Constants: `Send_Process_Ids, Archive_Node_Ids, Memos, Accounts,
  Minting_Account, MAX_SEND_AMOUNT, MIN_BURN_AMOUNT, TRANSACTION_FEE,
  INITIAL_BALANCE, TRANSACTION_WINDOW, TIME_INCREMENTS, PERMITTED_DRIFT,
  MAX_NUMBER_OF_ACCOUNTS, DEFAULT_MEMO, ARCHIVE_THRESHOLD,
  NUM_BLOCKS_TO_ARCHIVE, ARCHIVE_CHUNK_SIZE, ARCHIVE_CAPACITY,
  EMPTY_ARCHIVE_GUARD`
- Variables: `balances, transactions_by_height, blockchain, last_hash, now,
  archive_guard, ledger_to_archive, archive_to_ledger, last_node, pc,
  blocks_to_archive, first_blocks, num_sent_blocks, chunk_len, blocks`
- Required operators: `Init, Next, Spec, Termination,
  Archive_Nodes_Not_Overflowing, Constant_Balance_Sum,
  No_Duplicate_Transactions, Nonminting_Number_Stays_Limited,
  Blockchain_Is_A_Chain, Full_Invariant`
- Required actions: `Send(self), Create_Archive_Node(self),
  Archive_Node(self), Purge_Blocks(self)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine.

## Source record
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/ledger-archive/Ledger.tla
- https://github.com/dfinity/formal-models/blob/09151cf5ea555afe62c5055b4188cfc54c7f98bf/tla/README.md
