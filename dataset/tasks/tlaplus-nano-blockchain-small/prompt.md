# Natural-language formalization task

## Model

Model a finite historical version of the Nano block lattice. Two nodes each
own one private key, and each private key maps to one public key. Every node
keeps a local ledger indexed by block hash and a set of signed blocks that it
has received but not yet processed.

Use the exact finite source configuration. There are three available hashes,
two private keys, two public keys, and two nodes. The total genesis balance is
three. The source configuration also supplies distinct values for no hash and
no block.

The checker gives hashing a finite executable meaning. A new block uses an
unused hash. Recomputing the hash of an existing block returns its existing
hash. Once no unused hash remains, the checker takes an explicit unchanged
step instead of creating another block.

## State

Expose four state variables.

- `hashFunction` maps every finite hash to either its block or the no-block
  value.
- `lastHash` records the last calculated hash, or the no-hash value before any
  block exists.
- `distributedLedger` maps every node to its local hash-indexed ledger.
- `received` maps every node to the set of signed blocks waiting for local
  validation and processing.

The model starts with every hash unused, no last hash, empty ledgers, and empty
received sets.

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

Account ownership follows the chain of previous hashes back to its genesis or
open block. An account's top block is the block with no later block that names
it as a predecessor. Send value is the difference between the previous
balance and the new balance.

## Communication

There are no explicit message channels. Creating a non-genesis block places
the same signed block into every node's `received` set. Each node later chooses
one received block, validates it against its own ledger, adds it to that local
ledger when valid, and removes it from its own received set. Nodes may process
the broadcast at different times.

The genesis action is different: it creates one signed genesis block and adds
it directly to every node's ledger in one transition.

## Transitions

Preserve these source transition boundaries and their parameter order.

- `CreateGenesisBlock(privateKey)` can run only before a genesis block exists.
  It builds the genesis block for the key's public account, assigns a finite
  hash, signs it, and installs it in every node's ledger.
- `CreateOpenBlock(node)` builds a valid open block for the node's account from
  a known send to that account, hashes and signs it, then broadcasts it.
- `ProcessOpenBlock(node, signedBlock)` checks the source send, requires the
  account to be unopened, recomputes the hash, validates the signature, and
  installs the block in that node's ledger.
- `CreateSendBlock(node)` extends an account owned by the node. The new balance
  cannot exceed the previous balance. It chooses a destination, hashes and
  signs the block, then broadcasts it.
- `ProcessSendBlock(node, signedBlock)` validates the previous block, balance,
  hash, and signature before installing the send locally.
- `CreateReceiveBlock(node)` extends an existing account with a valid source
  send addressed to that account, then hashes, signs, and broadcasts the
  receive block.
- `ProcessReceiveBlock(node, signedBlock)` also requires that the source send
  has not already been received or used to open an account before installing
  the block locally.
- `CreateChangeRepBlock(node)` extends an account owned by the node with a new
  representative, then hashes, signs, and broadcasts the block.
- `ProcessChangeRepBlock(node, signedBlock)` validates its predecessor, hash,
  and account signature before installing the block locally.
- `CreateBlock(node)` chooses one of the four non-genesis creation actions.
- `ProcessBlock(node)` chooses one block from that node's received set, runs
  the matching processing action, and removes the block from that set.
- `StutterWhenHashesDepleted` leaves all four state variables unchanged.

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

- `TypeInvariant` checks the finite hash-function range and the protocol state
  types for the last hash, every local ledger, and every received set.
- `SafetyInvariant` is the protocol cryptographic invariant. Every confirmed
  nonempty ledger entry at every node must carry a signature matching both its
  account's public key and its block hash.

The source also defines a balance property, but the exact checker safety
property does not include it. Do not silently add it to `SafetyInvariant`.
The unchanged small configuration checks `TypeInvariant` and
`SafetyInvariant`, uses `View`, and runs `Spec`.

## Observable Interface

Expose exactly these source names and parameter lists.

- Constants: `CalculateHash`, `Hash`, `NoHashVal`, `PrivateKey`, `PublicKey`,
  `Node`, `GenesisBalance`, `NoBlockVal`
- Variables: `hashFunction`, `lastHash`, `distributedLedger`, `received`
- Required checker action: `Next`
- Checker operators: `Vars`, `View`, `KeyPair`, `Ownership`,
  `UndefinedHashesExist`, `HashOf(block)`,
  `CalculateHashImpl(block, oldLastHash, newLastHash)`, `TypeInvariant`,
  `SafetyInvariant`, `Init`, `CreateGenesisBlock(privateKey)`,
  `CreateBlock(node)`, `ProcessBlock(node)`, `StutterWhenHashesDepleted`,
  `Spec`
- Protocol helpers: `SignHash(hash, privateKey)`,
  `ValidateSignature(signature, expectedPublicKey, expectedHash)`,
  `ValidateOpenBlock(ledger, block)`, `ValidateSendBlock(ledger, block)`,
  `ValidateReceiveBlock(ledger, block)`, `ValidateChangeBlock(ledger, block)`

You may add helper operators and auxiliary state. Do not rename or omit the
required observable state or source transition boundaries.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Preserve
the exact observable names and action parameters. Auxiliary local modules are
allowed.

## Source record
This prompt only paraphrases the pinned upstream
[checker root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/MCNano.tla),
[protocol model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/Nano.tla),
[small configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/MCNanoSmall.cfg),
and [result manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/manifest.json).
