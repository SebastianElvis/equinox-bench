--------------------------- MODULE Solution ---------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Replica, Client, Value, InitialValue, NoClient, NoReplica,
          Home, ReadQ, WriteQ, MaxCounter, MaxEpoch, MaxNetwork

ASSUME /\ Replica # {}
       /\ Client # {}
       /\ Value # {}
       /\ InitialValue \in Value
       /\ NoClient \notin Client
       /\ NoReplica \notin Replica
       /\ Home \in SUBSET Replica
       /\ Home # {}
       /\ ReadQ \in 1..Cardinality(Replica)
       /\ WriteQ \in 1..Cardinality(Replica)
       /\ MaxCounter \in Nat \ {0}
       /\ MaxEpoch \in Nat \ {0}
       /\ MaxNetwork \in Nat \ {0}

Clock == [Client -> 0..MaxCounter]
Version == [value : Value, clock : Clock]
Hint == [target : Replica, version : Version]
Kind == {"write", "writeAck", "read", "readResp",
         "repair", "hint", "hintAck"}
Message ==
  [kind : Kind,
   client : Client \cup {NoClient},
   src : Replica \cup {NoReplica},
   dst : Replica \cup {NoReplica},
   target : Replica \cup {NoReplica},
   epoch : 0..MaxEpoch,
   versions : SUBSET Version]

ZeroClock == [c \in Client |-> 0]
InitialVersion == [value |-> InitialValue, clock |-> ZeroClock]

Dominates(x, y) ==
  /\ \A c \in Client : y.clock[c] <= x.clock[c]
  /\ \E c \in Client : y.clock[c] < x.clock[c]

Maximal(S) == {x \in S : ~(\E y \in S : Dominates(y, x))}

MaxAt(S, c) ==
  CHOOSE n \in 0..MaxCounter :
    /\ \A v \in S : v.clock[c] <= n
    /\ \A m \in 0..MaxCounter :
         (\A v \in S : v.clock[c] <= m) => n <= m

JoinClock(S) == [c \in Client |-> MaxAt(S, c)]

Msg(k, c, s, d, t, e, vs) ==
  [kind |-> k, client |-> c, src |-> s, dst |-> d,
   target |-> t, epoch |-> e, versions |-> vs]

VARIABLES up, store, hints, phase, epoch, context, pending,
          writeAcks, readAcks, readSeen, network

vars == <<up, store, hints, phase, epoch, context, pending,
          writeAcks, readAcks, readSeen, network>>

Init ==
  /\ up = Replica
  /\ store = [r \in Replica |-> {InitialVersion}]
  /\ hints = [r \in Replica |-> {}]
  /\ phase = [c \in Client |-> "idle"]
  /\ epoch = [c \in Client |-> 0]
  /\ context = [c \in Client |-> {InitialVersion}]
  /\ pending = [c \in Client |-> {}]
  /\ writeAcks = [c \in Client |-> {}]
  /\ readAcks = [c \in Client |-> {}]
  /\ readSeen = [c \in Client |-> {}]
  /\ network = {}

BeginWrite(c, val) ==
  LET base == JoinClock(context[c])
      nv == [value |-> val,
             clock |-> [base EXCEPT ![c] = @ + 1]]
  IN
  /\ c \in Client
  /\ val \in Value
  /\ phase[c] = "idle"
  /\ epoch[c] < MaxEpoch
  /\ base[c] < MaxCounter
  /\ phase' = [phase EXCEPT ![c] = "writing"]
  /\ epoch' = [epoch EXCEPT ![c] = @ + 1]
  /\ pending' = [pending EXCEPT ![c] = {nv}]
  /\ writeAcks' = [writeAcks EXCEPT ![c] = {}]
  /\ readAcks' = [readAcks EXCEPT ![c] = {}]
  /\ readSeen' = [readSeen EXCEPT ![c] = {}]
  /\ UNCHANGED <<up, store, hints, context, network>>

RetryWrite(c, target, holder) ==
  /\ c \in Client
  /\ target \in Home
  /\ holder \in up
  /\ phase[c] = "writing"
  /\ pending[c] # {}
  /\ IF target \in up
        THEN holder = target
        ELSE holder \notin Home
  /\ Cardinality(network \cup {Msg("write", c, NoReplica, holder, target,
              epoch[c], pending[c])}) <= MaxNetwork
  /\ network' =
       network \cup
         {Msg("write", c, NoReplica, holder, target,
              epoch[c], pending[c])}
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

DeliverWrite(m) ==
  /\ m \in network
  /\ m.kind = "write"
  /\ m.client \in Client
  /\ m.dst \in up
  /\ m.target \in Home
  /\ m.versions \in SUBSET Version
  /\ Cardinality(m.versions) = 1
  /\ store' =
       [store EXCEPT ![m.dst] = Maximal(@ \cup m.versions)]
  /\ hints' =
       IF m.dst = m.target
         THEN hints
         ELSE
           [hints EXCEPT
              ![m.dst] =
                @ \cup
                  {[target |-> m.target,
                    version |-> CHOOSE v \in m.versions : TRUE]}]
  /\ network' =
       (network \ {m}) \cup
         {Msg("writeAck", m.client, m.dst, NoReplica, m.target,
              m.epoch, m.versions)}
  /\ UNCHANGED <<up, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

DeliverWriteAck(m) ==
  /\ m \in network
  /\ m.kind = "writeAck"
  /\ m.client \in Client
  /\ network' = network \ {m}
  /\ writeAcks' =
       IF /\ phase[m.client] = "writing"
          /\ epoch[m.client] = m.epoch
          /\ pending[m.client] = m.versions
          /\ m.src \in Replica
         THEN [writeAcks EXCEPT ![m.client] = @ \cup {m.src}]
         ELSE writeAcks
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 readAcks, readSeen>>

CompleteWrite(c) ==
  /\ c \in Client
  /\ phase[c] = "writing"
  /\ Cardinality(writeAcks[c]) >= WriteQ
  /\ phase' = [phase EXCEPT ![c] = "idle"]
  /\ context' = [context EXCEPT ![c] = pending[c]]
  /\ UNCHANGED <<up, store, hints, epoch, pending, writeAcks,
                 readAcks, readSeen, network>>

BeginRead(c) ==
  /\ c \in Client
  /\ phase[c] = "idle"
  /\ epoch[c] < MaxEpoch
  /\ phase' = [phase EXCEPT ![c] = "reading"]
  /\ epoch' = [epoch EXCEPT ![c] = @ + 1]
  /\ pending' = [pending EXCEPT ![c] = {}]
  /\ writeAcks' = [writeAcks EXCEPT ![c] = {}]
  /\ readAcks' = [readAcks EXCEPT ![c] = {}]
  /\ readSeen' = [readSeen EXCEPT ![c] = {}]
  /\ UNCHANGED <<up, store, hints, context, network>>

RetryRead(c, r) ==
  /\ c \in Client
  /\ r \in up
  /\ phase[c] = "reading"
  /\ Cardinality(network \cup {Msg("read", c, NoReplica, r, NoReplica,
              epoch[c], {})}) <= MaxNetwork
  /\ network' =
       network \cup
         {Msg("read", c, NoReplica, r, NoReplica,
              epoch[c], {})}
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

DeliverRead(m) ==
  /\ m \in network
  /\ m.kind = "read"
  /\ m.client \in Client
  /\ m.dst \in up
  /\ network' =
       (network \ {m}) \cup
         {Msg("readResp", m.client, m.dst, NoReplica, NoReplica,
              m.epoch, store[m.dst])}
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

DeliverReadResp(m) ==
  /\ m \in network
  /\ m.kind = "readResp"
  /\ m.client \in Client
  /\ network' = network \ {m}
  /\ IF /\ phase[m.client] = "reading"
        /\ epoch[m.client] = m.epoch
        /\ m.src \in Replica
       THEN
         /\ readAcks' =
              [readAcks EXCEPT ![m.client] = @ \cup {m.src}]
         /\ readSeen' =
              [readSeen EXCEPT ![m.client] = @ \cup m.versions]
       ELSE
         /\ UNCHANGED <<readAcks, readSeen>>
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 writeAcks>>

CompleteRead(c) ==
  /\ c \in Client
  /\ phase[c] = "reading"
  /\ Cardinality(readAcks[c]) >= ReadQ
  /\ phase' = [phase EXCEPT ![c] = "repairing"]
  /\ context' = [context EXCEPT ![c] = Maximal(readSeen[c])]
  /\ UNCHANGED <<up, store, hints, epoch, pending, writeAcks,
                 readAcks, readSeen, network>>

RetryRepair(c, r) ==
  /\ c \in Client
  /\ phase[c] = "repairing"
  /\ r \in up
  /\ r \in Home \cup readAcks[c]
  /\ Cardinality(network \cup {Msg("repair", c, NoReplica, r, NoReplica,
              epoch[c], context[c])}) <= MaxNetwork
  /\ network' =
       network \cup
         {Msg("repair", c, NoReplica, r, NoReplica,
              epoch[c], context[c])}
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

DeliverRepair(m) ==
  /\ m \in network
  /\ m.kind = "repair"
  /\ m.dst \in up
  /\ store' =
       [store EXCEPT ![m.dst] = Maximal(@ \cup m.versions)]
  /\ network' = network \ {m}
  /\ UNCHANGED <<up, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

FinishRead(c) ==
  /\ c \in Client
  /\ phase[c] = "repairing"
  /\ phase' = [phase EXCEPT ![c] = "idle"]
  /\ UNCHANGED <<up, store, hints, epoch, context, pending,
                 writeAcks, readAcks, readSeen, network>>

RetryHint(holder, target, ver) ==
  /\ holder \in up
  /\ target \in up
  /\ ver \in Version
  /\ [target |-> target, version |-> ver] \in hints[holder]
  /\ Cardinality(network \cup {Msg("hint", NoClient, holder, target, target, 0, {ver})}) <= MaxNetwork
  /\ network' =
       network \cup
         {Msg("hint", NoClient, holder, target, target, 0, {ver})}
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

DeliverHint(m) ==
  LET ver == CHOOSE v \in m.versions : TRUE IN
  /\ m \in network
  /\ m.kind = "hint"
  /\ m.src \in Replica
  /\ m.dst \in up
  /\ m.target = m.dst
  /\ Cardinality(m.versions) = 1
  /\ store' =
       [store EXCEPT ![m.dst] = Maximal(@ \cup m.versions)]
  /\ hints' =
       [hints EXCEPT
          ![m.src] =
            @ \ {[target |-> m.target, version |-> ver]}]
  /\ network' =
       (network \ {m}) \cup
         {Msg("hintAck", NoClient, m.dst, m.src, m.target,
              0, m.versions)}
  /\ UNCHANGED <<up, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

DeliverHintAck(m) ==
  LET ver == CHOOSE v \in m.versions : TRUE IN
  /\ m \in network
  /\ m.kind = "hintAck"
  /\ m.dst \in up
  /\ Cardinality(m.versions) = 1
  /\ hints' =
       [hints EXCEPT
          ![m.dst] =
            @ \ {[target |-> m.target, version |-> ver]}]
  /\ network' = network \ {m}
  /\ UNCHANGED <<up, store, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

Drop(m) ==
  /\ m \in network
  /\ network' = network \ {m}
  /\ UNCHANGED <<up, store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen>>

Crash(r) ==
  /\ r \in up
  /\ up' = up \ {r}
  /\ UNCHANGED <<store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen, network>>

Recover(r) ==
  /\ r \in Replica \ up
  /\ up' = up \cup {r}
  /\ UNCHANGED <<store, hints, phase, epoch, context, pending,
                 writeAcks, readAcks, readSeen, network>>

Next ==
  \/ \E c \in Client, val \in Value : BeginWrite(c, val)
  \/ \E c \in Client, t \in Replica, h \in Replica :
       RetryWrite(c, t, h)
  \/ \E m \in network : DeliverWrite(m)
  \/ \E m \in network : DeliverWriteAck(m)
  \/ \E c \in Client : CompleteWrite(c)
  \/ \E c \in Client : BeginRead(c)
  \/ \E c \in Client, r \in Replica : RetryRead(c, r)
  \/ \E m \in network : DeliverRead(m)
  \/ \E m \in network : DeliverReadResp(m)
  \/ \E c \in Client : CompleteRead(c)
  \/ \E c \in Client, r \in Replica : RetryRepair(c, r)
  \/ \E m \in network : DeliverRepair(m)
  \/ \E c \in Client : FinishRead(c)
  \/ \E h \in Replica :
       \E x \in hints[h] : RetryHint(h, x.target, x.version)
  \/ \E m \in network : DeliverHint(m)
  \/ \E m \in network : DeliverHintAck(m)
  \/ \E m \in network : Drop(m)
  \/ \E r \in Replica : Crash(r)
  \/ \E r \in Replica : Recover(r)

TypeOK ==
  /\ up \in SUBSET Replica
  /\ store \in [Replica -> SUBSET Version]
  /\ hints \in [Replica -> SUBSET Hint]
  /\ phase \in [Client -> {"idle", "writing", "reading", "repairing"}]
  /\ epoch \in [Client -> 0..MaxEpoch]
  /\ context \in [Client -> SUBSET Version]
  /\ pending \in [Client -> SUBSET Version]
  /\ \A c \in Client : Cardinality(pending[c]) <= 1
  /\ writeAcks \in [Client -> SUBSET Replica]
  /\ readAcks \in [Client -> SUBSET Replica]
  /\ readSeen \in [Client -> SUBSET Version]
  /\ network \in SUBSET Message

CanonicalStores ==
  \A r \in Replica : store[r] = Maximal(store[r])

CanonicalContexts ==
  \A c \in Client : context[c] = Maximal(context[c])

Safety == TypeOK /\ CanonicalStores /\ CanonicalContexts

StateConstraint == Cardinality(network) <= MaxNetwork
Symmetry == Permutations(Client)

UpQuorum == Cardinality(up) >= ReadQ

StableReadProgress ==
  <>([]UpQuorum)
    => \A c \in Client :
         (phase[c] = "reading") ~> (phase[c] # "reading")

Liveness == StableReadProgress

RetryFairness ==
  /\ \A c \in Client :
       SF_vars(\E t \in Replica, h \in Replica : RetryWrite(c, t, h))
  /\ \A c \in Client, r \in Replica :
       SF_vars(RetryRead(c, r))
  /\ \A c \in Client :
       SF_vars(\E r \in Replica : RetryRepair(c, r))
  /\ SF_vars(
       \E h \in Replica :
         \E x \in hints[h] : RetryHint(h, x.target, x.version))

DeliveryFairness ==
  /\ SF_vars(\E m \in network : DeliverWrite(m))
  /\ SF_vars(\E m \in network : DeliverWriteAck(m))
  /\ \A c \in Client, r \in Replica :
       SF_vars(
         \E m \in network :
           /\ m.kind = "read"
           /\ m.client = c
           /\ m.dst = r
           /\ phase[c] = "reading"
           /\ m.epoch = epoch[c]
           /\ DeliverRead(m))
  /\ \A c \in Client, r \in Replica :
       SF_vars(
         \E m \in network :
           /\ m.kind = "readResp"
           /\ m.client = c
           /\ m.src = r
           /\ phase[c] = "reading"
           /\ m.epoch = epoch[c]
           /\ DeliverReadResp(m))
  /\ SF_vars(\E m \in network : DeliverRepair(m))
  /\ SF_vars(\E m \in network : DeliverHint(m))
  /\ SF_vars(\E m \in network : DeliverHintAck(m))

Service(m) ==
  \/ Drop(m)
  \/ DeliverWrite(m)
  \/ DeliverWriteAck(m)
  \/ DeliverRead(m)
  \/ DeliverReadResp(m)
  \/ DeliverRepair(m)
  \/ DeliverHint(m)
  \/ DeliverHintAck(m)

MessageServiceFairness ==
  WF_vars(\E m \in network : Service(m))

CompletionFairness ==
  /\ \A c \in Client : WF_vars(CompleteWrite(c))
  /\ \A c \in Client : WF_vars(CompleteRead(c))

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ RetryFairness
  /\ DeliveryFairness
  /\ MessageServiceFairness
  /\ CompletionFairness

=======================================================================
