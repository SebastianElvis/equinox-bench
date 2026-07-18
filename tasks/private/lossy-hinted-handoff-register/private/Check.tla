------------------------------ MODULE Check ------------------------------
EXTENDS Solution, Naturals, FiniteSets, TLC

HiddenVars ==
  <<up, store, hints, phase, epoch, context, pending,
    writeAcks, readAcks, readSeen, network>>

HiddenMaximal(S) ==
  {x \in S :
    ~(\E y \in S :
       /\ \A c \in Client : x.clock[c] <= y.clock[c]
       /\ \E c \in Client : x.clock[c] < y.clock[c])}

HiddenInitial ==
  [value |-> InitialValue, clock |-> [c \in Client |-> 0]]

HiddenCanonical ==
  /\ \A r \in Replica : store[r] = HiddenMaximal(store[r])
  /\ \A c \in Client : context[c] = HiddenMaximal(context[c])

HiddenHintTyped ==
  \A h \in Replica :
    \A x \in hints[h] :
      /\ x.target \in Home
      /\ x.version.value \in Value
      /\ x.version.clock \in [Client -> 0..MaxCounter]

HiddenSafety == TypeOK /\ HiddenCanonical /\ HiddenHintTyped

ReachWriting == \E c \in Client : phase[c] = "writing"
ReachWriteAck == \E c \in Client : writeAcks[c] # {}
ReachHint == \E h \in Replica : hints[h] # {}
ReachReading == \E c \in Client : phase[c] = "reading"
ReachReadQuorum ==
  \E c \in Client : Cardinality(readAcks[c]) >= ReadQ
ReachRepairing == \E c \in Client : phase[c] = "repairing"
ReachCrash == up # Replica
ReachSibling ==
  \E r \in Replica :
    \E x, y \in store[r] :
      /\ x # y
      /\ ~(\A c \in Client : x.clock[c] <= y.clock[c])
      /\ ~(\A c \in Client : y.clock[c] <= x.clock[c])
ReachHandoffDelivered ==
  \E h \in Replica :
    \E x \in hints[h] : x.version \in store[x.target]

NoWriting == ~ReachWriting
NoWriteAck == ~ReachWriteAck
NoHint == ~ReachHint
NoReading == ~ReachReading
NoReadQuorum == ~ReachReadQuorum
NoRepairing == ~ReachRepairing
NoCrash == ~ReachCrash
NoSibling == ~ReachSibling
NoHandoffDelivered == ~ReachHandoffDelivered

Chosen == CHOOSE c \in Client : TRUE
Blocked == CHOOSE r \in Replica : TRUE

InvokeRead == BeginRead(Chosen)
LiveRetryRead(c, r) ==
  /\ Cardinality(network) < MaxNetwork
  /\ RetryRead(c, r)
RetryReads == \E r \in Replica : LiveRetryRead(Chosen, r)
DeliverRequests ==
  \E m \in network : DeliverRead(m)
DeliverResponses ==
  \E m \in network : DeliverReadResp(m)
DeliverRequestFrom(r) ==
  \E m \in network :
    /\ m.kind = "read"
    /\ m.dst = r
    /\ DeliverRead(m)
DeliverResponseFrom(r) ==
  \E m \in network :
    /\ m.kind = "readResp"
    /\ m.src = r
    /\ DeliverReadResp(m)
CompleteChosen == CompleteRead(Chosen)

ReadNext ==
  InvokeRead \/ RetryReads \/ DeliverRequests \/
  DeliverResponses \/ CompleteChosen

ReadFairness ==
  /\ WF_HiddenVars(InvokeRead)
  /\ \A r \in Replica : SF_HiddenVars(LiveRetryRead(Chosen, r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverRequestFrom(r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverResponseFrom(r))
  /\ WF_HiddenVars(CompleteChosen)

FairReadSpec ==
  /\ Init
  /\ [][ReadNext]_HiddenVars
  /\ ReadFairness

NoRetrySpec ==
  /\ Init
  /\ [][ReadNext]_HiddenVars
  /\ WF_HiddenVars(InvokeRead)
  /\ \A r \in Replica : SF_HiddenVars(DeliverRequestFrom(r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverResponseFrom(r))
  /\ WF_HiddenVars(CompleteChosen)

NoRequestDeliverySpec ==
  /\ Init
  /\ [][ReadNext]_HiddenVars
  /\ WF_HiddenVars(InvokeRead)
  /\ \A r \in Replica : SF_HiddenVars(LiveRetryRead(Chosen, r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverResponseFrom(r))
  /\ WF_HiddenVars(CompleteChosen)

NoResponseDeliverySpec ==
  /\ Init
  /\ [][ReadNext]_HiddenVars
  /\ WF_HiddenVars(InvokeRead)
  /\ \A r \in Replica : SF_HiddenVars(LiveRetryRead(Chosen, r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverRequestFrom(r))
  /\ WF_HiddenVars(CompleteChosen)

NoCompletionSpec ==
  /\ Init
  /\ [][ReadNext]_HiddenVars
  /\ WF_HiddenVars(InvokeRead)
  /\ \A r \in Replica : SF_HiddenVars(LiveRetryRead(Chosen, r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverRequestFrom(r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverResponseFrom(r))

HiddenReadCompletes == <>(phase[Chosen] = "repairing")

HiddenService(m) ==
  \/ Drop(m)
  \/ DeliverWrite(m)
  \/ DeliverWriteAck(m)
  \/ DeliverRead(m)
  \/ DeliverReadResp(m)
  \/ DeliverRepair(m)
  \/ DeliverHint(m)
  \/ DeliverHintAck(m)

HiddenRequiredFairness ==
  /\ \A c \in Client, r \in Replica : SF_HiddenVars(RetryRead(c, r))
  /\ \A c \in Client, r \in Replica :
       SF_HiddenVars(
         \E m \in network :
           /\ m.kind = "read"
           /\ m.client = c
           /\ m.dst = r
           /\ phase[c] = "reading"
           /\ m.epoch = epoch[c]
           /\ DeliverRead(m))
  /\ \A c \in Client, r \in Replica :
       SF_HiddenVars(
         \E m \in network :
           /\ m.kind = "readResp"
           /\ m.client = c
           /\ m.src = r
           /\ phase[c] = "reading"
           /\ m.epoch = epoch[c]
           /\ DeliverReadResp(m))
  /\ SF_HiddenVars(
       \E c \in Client, t \in Replica, h \in Replica :
         RetryWrite(c, t, h))
  /\ SF_HiddenVars(
       \E c \in Client, r \in Replica : RetryRepair(c, r))
  /\ SF_HiddenVars(
       \E h \in Replica :
         \E x \in hints[h] : RetryHint(h, x.target, x.version))
  /\ SF_HiddenVars(\E m \in network : DeliverWrite(m))
  /\ SF_HiddenVars(\E m \in network : DeliverWriteAck(m))
  /\ SF_HiddenVars(\E m \in network : DeliverRepair(m))
  /\ SF_HiddenVars(\E m \in network : DeliverHint(m))
  /\ SF_HiddenVars(\E m \in network : DeliverHintAck(m))
  /\ SF_HiddenVars(\E m \in network : HiddenService(m))
  /\ \A c \in Client : WF_HiddenVars(CompleteWrite(c))
  /\ \A c \in Client : WF_HiddenVars(CompleteRead(c))

CrashPermanent ==
  \E r \in up : Crash(r)

TransientNext == InvokeRead \/ CrashPermanent

TransientLossSpec ==
  /\ Init
  /\ [][TransientNext]_HiddenVars
  /\ WF_HiddenVars(InvokeRead)
  /\ WF_HiddenVars(CrashPermanent)

ClogRetry == LiveRetryRead(Chosen, Blocked)
ClogCrash == Crash(Blocked)
ClogService ==
  \E m \in network : Drop(m) \/ DeliverRead(m) \/ DeliverReadResp(m)
ClogNext ==
  InvokeRead \/ ClogRetry \/ ClogCrash \/ RetryReads \/
  DeliverRequests \/ DeliverResponses \/ CompleteChosen \/ ClogService

ClogFairSpec ==
  /\ Init
  /\ [][ClogNext]_HiddenVars
  /\ WF_HiddenVars(InvokeRead)
  /\ WF_HiddenVars(ClogRetry)
  /\ WF_HiddenVars(ClogCrash)
  /\ SF_HiddenVars(ClogService)
  /\ \A r \in Replica \ {Blocked} :
       SF_HiddenVars(LiveRetryRead(Chosen, r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverRequestFrom(r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverResponseFrom(r))
  /\ WF_HiddenVars(CompleteChosen)

ClogNoServiceSpec ==
  /\ Init
  /\ [][ClogNext]_HiddenVars
  /\ WF_HiddenVars(InvokeRead)
  /\ WF_HiddenVars(ClogRetry)
  /\ WF_HiddenVars(ClogCrash)
  /\ \A r \in Replica \ {Blocked} :
       SF_HiddenVars(LiveRetryRead(Chosen, r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverRequestFrom(r))
  /\ \A r \in Replica : SF_HiddenVars(DeliverResponseFrom(r))
  /\ WF_HiddenVars(CompleteChosen)

=========================================================================
