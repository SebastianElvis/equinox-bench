# Natural-language formalization task

## Model

Model a software-defined perimeter with five roles: one legitimate user, an
SDP controller, a deny-by-default firewall, a target server, and an attacker.
The control plane uses single-packet authorization (SPA). The data plane uses
the three messages of TCP connection setup. Configuration records give the
user identity and key, the controller and server endpoints, and the attacker
address. A flag says whether the user and attacker share an address through
NAT. Use integer XOR as the finite encryption abstraction.

## State

Keep each role's control state and logs. Keep FIFO sequences for SPA messages,
firewall commands, firewall data packets, and user, attacker, and server TCP
packets. The user records its timestamp, SPA sessions, and TCP link. The
controller records accepted, replayed, and spoofed sessions. The firewall
records active four-tuple allow rules and dropped packets. The attacker records
captured control and data knowledge, forged sessions, counters, and attempted
links. The server records TCP links.

Initially, the roles load their configuration. All channels, logs, rules, and
links are empty. The user is ready to authenticate, the controller and firewall
are working, the server is listening, and the attacker is listening.

## Communication

An SPA record contains its endpoints, client identity, timestamp, encrypted
client and server endpoints, a keyed integrity value, and an origin tag. A
firewall command adds a four-tuple TCP allow rule. TCP messages contain source
and destination endpoints, a SYN, SYN-ACK, or ACK flag, and an origin tag.
Queue processing removes the head. Sending appends to the tail.

## Transitions

- The user starts authentication and connection together. It increments its
  timestamp, sends an SPA record, records the session, creates one SYN-sent
  link, and sends the SYN to the firewall.
- The controller consumes the next SPA record. A repeated identity/timestamp is
  logged as replay. A failed identity and integrity check is logged as spoof.
  Otherwise the controller records success and asks the firewall to add the
  decrypted exact four-tuple rule.
- The firewall installs add commands. For each endpoint SYN or ACK, it forwards
  the packet only when an exact active allow rule matches; otherwise it drops
  and logs the packet.
- After a first user SYN was dropped, the user may resend it once the matching
  rule exists. A matching SYN-ACK establishes the user link and emits ACK.
- The server consumes a valid SYN, creates a SYN-received link if it is new,
  and returns SYN-ACK to the tagged sender. A matching ACK establishes it.
- The attacker may nondeterministically capture previously unknown legitimate
  SPA or data messages without removing them from the network.
- Captured SPA knowledge may be consumed to send either a timestamp-incremented
  spoof with the old integrity value or an exact replay. The attacker may also
  attempt a TCP SYN using encrypted endpoint fields from a forged SPA, or use
  endpoint fields captured from data traffic. A matching SYN-ACK establishes
  the attacker link and causes its final ACK.
- `Next` is the disjunction of the fifteen role actions above, and `Spec`
  permits stuttering over the complete state.

## Faults

The attacker can eavesdrop, replay, spoof, and probe. The network itself does
not lose or reorder queued messages. The firewall can drop data packets that
have no matching rule. NAT may give the attacker and user the same source IP,
but their selected local-port ranges are distinct.

## Fairness

`FairSpec` adds weak fairness separately for every role action in `Next`.

## Properties

The safety checks require that no attacker TCP link becomes established and no
attacker SPA session is accepted. The temporal checks cover legitimate SPA and
data availability, resistance to denial of service, server concealment,
agreement between accepted SPA sessions and firewall rules, and correct
firewall forwarding. Preserve the upstream configured property operators.

## Observable Interface

Expose the variables `uState`, `uIP`, `uID`, `Key`, `uTstamp`, `uSDPSvrInfo`,
`uSvrInfo`, `uTCPLinkSet`, `uAuthSession`, `uChannel`, `SDPSvrState`,
`SDPSucSession`, `Account`, `SDPSvrInfo`, `ReplayCount`, `SpoofCount`,
`ReplaySession`, `SpoofSession`, `AuthChannel`, `FwState`, `AclRuleSet`,
`AgedRuleSet`, `DropPackets`, `FwCtlChannel`, `FwDataChannel`, `aState`,
`AuthKnowledge`, `aSession`, `aTCPLinkSet`, `sniffCount`, `CapAuthMsg`,
`aCounter`, `aIP`, `DataKnowledge`, `CapDataMsg`, `aChannel`, `sState`,
`sTCPLinkSet`, `sSvrInfo`, and `sChannel`.

Expose actions `UsrConnectServerEnhance`, `UsrRcvSynAck`, `UsrReConnectServer`,
`SDPSvrProcSpaAuthEx`, `FwProcAclCfg`, `FwProcEndPointAccessEx`,
`AttackerSniffAuthChannel`, `AttackerSpoofAuth`, `AttackerReplayAuth`,
`AttackerBrutalAttck`, `AttackerSniffDataChannel`, `AttackerProbeSvr`,
`AttackerRcvSynAck`, `ServerRcvTCPSyn`, and `ServerRcvTcpAck`. Also expose
`Init`, `Next`, `Spec`, `FairSpec`, `SPASafeLaw`, `DataAccessSafeLaw`,
`SPA_AvailableProperty`, `SPA_AntiDosProperty`, `UserAccessAvailProperty`,
`SvrHidenProperty`, `FwRuleConsistentProperty`, and `FwCorrectProperty`.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Preserve
the configured constants and the behavior described above.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[improved SDP model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/SPA_Attack_New.tla),
[model configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/SDP_Attack_New_Solution_Spec/MC.cfg),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/SDP_Verification/README.md).
The upstream README links the
[published paper](https://doi.org/10.1145/3558819.3558826).
