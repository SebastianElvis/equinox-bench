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

The checker gives hashing a finite executable meaning. A new block uses an
unused hash. Recomputing the hash of an existing block returns its existing
hash. `O7` reports whether an unused hash exists. `O1(block, oldLastHash,
newLastHash)` applies the hash lookup, sets the new last hash, and stores the
block. Once no unused hash remains, the checker takes an explicit unchanged
step instead of creating another block.

## State

Expose four state variables.

- `V2` maps every finite hash to either its block or the no-block
  value.
- `V3` records the last calculated hash, or the no-hash value before any
  block exists.
- `V1` maps every node to its local hash-indexed ledger.
- `V4` maps every node to the set of signed blocks waiting for local
  validation and processing.

The model starts with every hash unused, no last hash, empty ledgers, and empty
received sets.

`O2` chooses a surjective private-to-public key mapping. `O3` chooses a node-to-
private-key mapping that covers every private key. `O8` is the tuple of the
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
open block. An account's top block is the block with no later block that names
it as a predecessor. Send value is the difference between the previous
balance and the new balance.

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

- The genesis-creation action takes a private key. It can run only before a
  genesis block exists. It builds the genesis block for the key's public
  account, assigns a finite hash, signs it, and installs it in every node's
  ledger.
- The open-block creation action takes a node. It builds a valid open block for
  the node's account from a known send to that account. It hashes, signs, and
  broadcasts the block. The matching processing action takes a node and a
  signed block. It checks the source send, requires the account to be unopened,
  recomputes the hash, validates the signature, and installs the block in that
  node's ledger.
- The send-block creation action takes a node and extends an account that the
  node owns. The new balance cannot exceed the previous balance. The action
  chooses a destination, hashes and signs the block, and broadcasts it. The
  matching processing action takes a node and a signed block. It validates the
  previous block, balance, hash, and signature before it installs the send
  locally.
- The receive-block creation action takes a node. It extends an existing
  account with a valid source send addressed to that account. It then hashes,
  signs, and broadcasts the receive block. The matching processing action
  takes a node and a signed block. It also requires that the source send was
  not received before and was not used to open an account. It then installs
  the block locally.
- The representative-change creation action takes a node. It extends an
  account that the node owns with a new representative. It then hashes, signs,
  and broadcasts the block. The matching processing action takes a node and a
  signed block. It validates the predecessor, hash, and account signature
  before it installs the block locally.
- An aggregate creation action takes a node and chooses one of the four
  non-genesis creation actions. An aggregate processing action takes a node,
  chooses one block from that node's received set, runs the matching processing
  action, and removes the block from that set.
- `O5` leaves all four state variables unchanged.

`Next` chooses genesis creation, non-genesis creation for one node, or local
processing for one node while an unused hash exists. After all hashes are
used, it chooses only the explicit unchanged action. `Spec` starts in `Init`
and permits stuttering over all four state variables.

## Faults

Do not add node crashes, recovery, message loss, duplication, forks,
Byzantine nodes, hash collisions, forged signatures, or weak memory. Different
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
