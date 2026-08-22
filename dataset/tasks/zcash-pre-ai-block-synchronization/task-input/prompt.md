# Natural-language formalization task

## Model

Model a finite peer-to-peer block synchronization protocol. Each peer has an
address, a finite set of blocks, and a sequence of known remote peers. A
listener process handles incoming messages for each peer. A second process for
each peer opens a connection, requests missing blocks, and repeats until its
local tip reaches the best remote tip it has observed.

The finite source configuration uses the source network named `Blockchain7`.
It has two peers with initial block counts two and one. Both peers know the
other peer. A block inventory response contains at most three blocks. Each
peer has two channel slots.

## State

`the_network` is the current sequence of peer records. Each record contains a
peer address, a set of block records, and a sequence of remote-peer records.
A block has a height, hash, and serialized value. A remote-peer record has an
address, last known tip height, and an established flag.

`channels` maps a local peer index and channel slot to a message with `header`
and `payload` fields. The header holds a command name after a message is sent.
The source's empty sentinel marks an unused header and payload.

`pc` records the control label of every listener and synchronizer process.
`stack` and the translated procedure-local variables hold call state. The
model starts with the configured network, empty channels, listeners at their
listening label, and synchronizers at their announce label.

## Communication

An address message announces a local peer. Receiving it sends a version
message. The version payload includes the receiving address, transmitting
address, and the sender's known start height. Handling a version updates the
stored remote tip and sends a version acknowledgement. Handling the
acknowledgement marks that remote connection as established.

A get-blocks message contains zero hashes when the requester has no blocks;
otherwise it contains the current local tip hash. The receiver starts at
height one for an empty hash list, or one height after the first supplied
hash. It selects blocks through the configured maximum response height and
sends their hashes in an inventory message. The requester changes that
inventory into a get-data message. The receiver resolves every requested hash
to block data. Incorporation unions those blocks into the requester's local
block set.

## Transitions

Preserve the source procedure and process boundaries.

- `announce(self)` sends the address message.
- `addr(self)` sends the version message.
- `version(self)` updates a remembered tip and sends the acknowledgement in
  two translated steps.
- `verack(self)` marks a connection established.
- `getblocks(self)` computes a bounded block set and sends its inventory in
  two translated steps.
- `request_blocks(self)` sends the get-blocks message.
- `inv(self)` sends the get-data message.
- `getdata(self)` resolves requested blocks and incorporates them in two
  translated steps.
- `LISTENER(self)` waits for a nonempty channel, dispatches on its command,
  clears the selected channel after handling it, and loops.
- `SYNCHRONIZER(self)` chooses a known remote peer, announces, waits for an
  established empty channel, remembers the best observed tip, requests blocks
  when behind, and either repeats or finishes after the local tip catches up.
- `Next` chooses any enabled protocol procedure, listener step, synchronizer
  step, or the source termination stutter.

## Faults

Do not add crashes, recovery, message loss, duplication, authentication,
Byzantine behavior, forks, or weak memory. Nondeterministic process scheduling
and source `CHOOSE` expressions are the only nondeterminism in this model.

## Fairness

`Spec` is `Init` followed by the stuttering closure of `Next`. It adds no weak
or strong fairness condition. Keep the source's explicit terminal stutter when
all processes are done.

## Properties

`ExistsSyncPath` is the exact source formula: there exist two peer indexes such
that eventually their tip heights are equal. Do not strengthen it by requiring
the peer indexes to differ.

`InductiveInvariant` is the exact source conjunction of
`ChainTipRespectsPeerSet`, `ValidBlockPropagation`, `BlockOrdering`,
`SyncProgress`, `ConnectionLimit`, and `ConsistentBlocksAcrossPeers`.
`SyncProgress` is temporal even though it appears in this named conjunction.
The unchanged config checks `ExistsSyncPath` and `InductiveInvariant` as
properties. The source also defines `Liveness` and `Termination`, but the exact
config does not select them.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxConnectionsPerPeer`, `MaxGetBlocksInvResponse`, `RunningBlockchain`, `defaultInitValue`
- Variables: `best_tip`, `block_header_hashes`, `blocks_data`, `channels`, `command`, `end_height`, `found_blocks`, `hash_count`, `hashes`, `local_peer_id`, `local_peer_id_`, `local_peer_id_a`, `local_peer_id_g`, `local_peer_id_i`, `local_peer_id_r`, `local_peer_id_v`, `local_peer_id_ve`, `local_peer_index`, `pc`, `remote_peer_blocks`, `remote_peer_id`, `remote_peer_id_`, `remote_peer_id_a`, `remote_peer_id_g`, `remote_peer_id_i`, `remote_peer_id_r`, `remote_peer_id_v`, `remote_peer_id_ve`, `stack`, `start_height`, `the_network`
- Actions: `Announce(self)`, `CheckSync(self)`, `HandleGetBlocksMsg(self)`, `HandleGetDataMsg(self)`, `HandleVersionMsg(self)`, `IncorporateBlocks(self)`, `LISTENER(self)`, `ListenerLoop(self)`, `Listening(self)`, `RequestInventory(self)`, `Requests(self)`, `SYNCHRONIZER(self)`, `SendInvMsg(self)`, `SendVerackMsg(self)`, `Terminating`, `addr(self)`, `announce(self)`, `getblocks(self)`, `getdata(self)`, `inv(self)`, `request_blocks(self)`, `verack(self)`, `version(self)`
- Operators: `BlockOrdering`, `ChainTipRespectsPeerSet`, `ConnectionLimit`, `ConsistentBlocksAcrossPeers`, `ExistsSyncPath`, `HandleVerackMsg(self)`, `InductiveInvariant`, `Init`, `Liveness`, `Next`, `PeerProcessDiffId`, `ProcSet`, `SendAddrMsg(self)`, `SendGetBlocksMsg(self)`, `SendGetDataMsg(self)`, `SendVersionMsg(self)`, `Spec`, `SyncProgress`, `Termination`, `ValidBlockPropagation`

## Deliverables

Write an executable module named `Solution` in direct TLA+. Keep the
observable names and exact action parameters. Auxiliary helpers and state are
allowed.
