# Natural-language formalization task

## Model

Model a finite historical version of a block-lattice cryptocurrency ledger. Two nodes each
own one private key, and each private key maps to one public key. Every node
keeps a local ledger indexed by block hash and a set of signed blocks that it
has received but not yet processed.

Use the exact finite source configuration. There are three available hashes,
two private keys, two public keys, and two nodes. The total genesis balance is
three. The source configuration also supplies distinct values for no hash and
no block.

The checker gives hashing a finite executable meaning. A hash is unused when
`V2` maps it to the no-block value. The hash of a block is computed as follows:

- If some hash in `Hash` already maps to the block in `V2`, the hash is one
  fixed hash among those hashes.
- Otherwise, the hash is one fixed unused hash.

Each fixed hash comes from a single deterministic choice over the set `Hash`.
It is never a nondeterministic choice among the candidate hashes. A new block
thus always gets the same unused hash in the same state. `O7` reports whether
an unused hash exists. `O1(block, oldLastHash, newLastHash)` computes the hash
of `block`. It requires `newLastHash` to equal that hash, and it sets `V2` at
that hash to `block`. Every creation and processing step uses `O1` with `V3`
as `oldLastHash` and the next value of `V3` as `newLastHash`. Thus every such
step sets `V3` to the hash of its block. Once no unused hash remains, the
checker takes an explicit unchanged step instead of creating another block.

## State

Expose four state variables.

- `V2` maps every finite hash to either its block or the no-block
  value.
- `V3` records the last calculated hash, or the no-hash value before any
  block exists.
- `V1` maps every node to its local hash-indexed ledger. Each ledger is a
  total function from every hash in `Hash` to a signed block or the no-block
  value.
- `V4` maps every node to the set of signed blocks waiting for local
  validation and processing.

Initially, `V2` maps every hash to the no-block value, and `V3` is the
no-hash value. Every ledger in `V1` maps every hash to the no-block value.
Every set in `V4` is empty.

`O2` is one fixed private-to-public key mapping that covers every public key.
`O3` is one fixed node-to-private-key mapping that covers every private key.
Each of them is a single deterministic choice over the set of all functions
of its type. A node owns the account whose public key `O2` gives for the
private key of that node in `O3`. `O8` is the tuple of the
four variables, and `O9` is the ledger-and-received-set view.

## Blocks and cryptographic checks

A signed block contains a protocol block and a signature. A signature records
the signed hash and the private key used to sign it. Validation obtains the
public key paired with that private key and checks both the expected public key
and expected hash.

The protocol supports five block kinds.

- A genesis block opens an account with the total genesis balance.
- A send block names the previous account block, the remaining balance, and a
  destination account.
- An open block creates a destination account from a send block and selects a
  representative.
- A receive block adds the value of one source send to an existing account.
- A change block changes an account's representative without changing funds.

Represent every block as a record. Its `"type"` field holds the block kind:
`"genesis"`, `"send"`, `"open"`, `"receive"`, or `"change"`. The other fields
depend on the kind.

- A genesis block has the fields `"type"`, `"account"`, and `"balance"`.
- A send block has the fields `"previous"`, `"balance"`, `"destination"`, and
  `"type"`.
- An open block has the fields `"account"`, `"source"`, `"rep"`, and
  `"type"`. The `"source"` field holds the hash of the send block, and the
  `"rep"` field holds the representative public key.
- A receive block has the fields `"previous"`, `"source"`, and `"type"`.
- A change block has the fields `"previous"`, `"rep"`, and `"type"`.

A signature is a record with the fields `"data"` and `"signedWith"`. The
`"data"` field holds the signed hash, and the `"signedWith"` field holds the
private key. A signed block is a record with the fields `"block"` and
`"signature"`. `V2` stores the protocol block without its signature. Every
ledger entry in `V1` and every element of a `V4` set is a signed block.

Account ownership follows the chain of previous hashes back to its genesis or
open block. The account of a block is the `"account"` field of that genesis or
open block. An account's top block is the block with no later block that names
it as a predecessor. Only the balance property uses the top block. The balance
at a block is its `"balance"` field for a genesis or send block. For an open
block, it is the value of its source send. For a receive block, it is the
balance at its previous block plus the value of its source send. For a change
block, it is the balance at its previous block. Send value is the balance at
the previous block minus the balance of the send block.

## Communication

There are no explicit message channels. Creating a non-genesis block places
the same signed block into every node's `V4` set. Each node later chooses
one received block, validates it against its own ledger, adds it to that local
ledger when valid, and removes it from its own received set. Nodes may process
the broadcast at different times.

The genesis action is different: it creates one signed genesis block and adds
it directly to every node's ledger in one transition.

## Transitions

Preserve these source transition boundaries and their parameter order.

Every creation action signs the block with the private key of its node (or
with its private-key parameter for genesis). The signature `"data"` field is
the new value of `V3`. A creation action other than genesis adds the signed
block to every set in `V4` and does not change `V1`. A processing action sets
the entry of its node's ledger at the new `V3` to the signed block. Every
processing action checks the signature against the new `V3`.

The send, receive, and representative-change creation actions name a
predecessor. The predecessor may be any hash whose entry in the creating
node's ledger is a block of the account that the node owns. It does not need
to be the top block of that account. Forks are therefore part of the source
behavior.

- The genesis-creation action takes a private key. It is enabled only while
  `V3` is the no-hash value. It builds the genesis block for the key's public
  account with the total genesis balance and computes its hash. It installs
  the signed block at that hash in every node's ledger in one step. It does
  not change `V4`.
- The open-block creation action takes a node. It chooses any representative
  public key and any source hash. The source hash must map in the node's
  ledger to a send block whose destination is the node's account. The action
  does not check whether the account is already open. It hashes, signs, and
  broadcasts the block. The matching processing action takes a node and a
  signed block. It checks the source send the same way in its own ledger,
  requires the account to be unopened in that ledger, recomputes the hash,
  validates the signature against the block's account, and installs the block
  in that node's ledger.
- The send-block creation action takes a node and a predecessor of the
  node's account. It chooses any destination public key and any new balance
  in `0..GenesisBalance`. The new balance cannot exceed the balance at the
  predecessor. The action hashes and signs the block, and broadcasts it. The
  matching processing action takes a node and a signed block. It requires the
  predecessor to exist in its own ledger and the balance to be at most the
  balance at the predecessor. It recomputes the hash, validates the signature
  against the account of the predecessor, and installs the send locally.
- The receive-block creation action takes a node and a predecessor of the
  node's account. It chooses any source hash that maps in the node's ledger to
  a send block whose destination is the account of the predecessor. The action
  does not check whether that send was already received. It then hashes,
  signs, and broadcasts the receive block. The matching processing action
  takes a node and a signed block. It checks the predecessor and source send
  the same way in its own ledger. It also requires that no open or receive
  block in that ledger names the same source hash. It recomputes the hash,
  validates the signature against the account of the predecessor, and
  installs the block locally.
- The representative-change creation action takes a node and a predecessor of
  the node's account. It chooses any new representative public key. It then
  hashes, signs, and broadcasts the block. The matching processing action
  takes a node and a signed block. It requires the predecessor to exist in its
  own ledger. It recomputes the hash, validates the signature against the
  account of the predecessor, and installs the block locally.
- An aggregate creation action takes a node and chooses one of the four
  non-genesis creation actions. An aggregate processing action takes a node,
  chooses one block from that node's received set, runs the matching processing
  action, and removes the block from that set. A block that no processing
  action accepts stays in the set.
- `O5` leaves all four state variables unchanged.

`Next` chooses genesis creation, non-genesis creation for one node, or local
processing for one node while an unused hash exists. After all hashes are
used, it chooses only the explicit unchanged action. `Spec` starts in `Init`
and permits stuttering over all four state variables.

## Faults

Do not add node crashes, recovery, message loss, duplication, extra fork
rules, Byzantine nodes, hash collisions, forged signatures, or weak memory. Different
local processing orders and nondeterministic choices of keys, nodes, blocks,
and block fields are already part of the source behavior.

## Fairness

The source specification has no weak or strong fairness condition. Do not add
one.

## Properties

Expose the exact source properties.

- `O6` checks the finite hash-function range and the protocol state
  types for the last hash, every local ledger, and every received set.
- `O4` is the protocol cryptographic invariant. Every confirmed
  nonempty ledger entry at every node must carry a signature matching both its
  account's public key and its block hash.

The source also defines a balance property, but the exact checker safety
property does not include it. Do not silently add it to `O4`.
The pinned source configuration checks `O6` and
`O4`, uses `O9`, and runs `Spec`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CalculateHash`, `GenesisBalance`, `Hash`, `NoBlockVal`, `NoHashVal`, `Node`, `PrivateKey`, `PublicKey`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: none
- Operators: `Init`, `Next`, `O1(block, oldLastHash, newLastHash)`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
