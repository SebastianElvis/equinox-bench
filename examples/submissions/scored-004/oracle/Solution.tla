----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Client, Batch, Node, Slot, None, MaxEra, InitialSlots, AckLimit
ASSUME /\ Client # {} /\ Batch # {} /\ Node # {} /\ Slot # {}
       /\ None \notin Client \cup Batch \cup Node \cup Slot
       /\ MaxEra \in Nat \ {0}
       /\ InitialSlots \in 1..Cardinality(Slot)
       /\ AckLimit \in Nat \ {0}

NodeLife == {"free", "live", "retired", "reclaimed"}
BatchLife == {"free", "open", "publishing", "published", "reclaimed"}
MaybeClient == Client \cup {None}
ClientPhase == {"idle", "active", "leaving", "stalled"}
MaybeSlot == Slot \cup {None}

VARIABLES globalEra, nodeLife, birthEra,
          batchState, batchOwner, batchMembers, minBirth, inserted,
          publishStamp, owed, acknowledged, batchRefs,
          enabledSlots, usable, slotSeq, activeCount, accessEra, ackCount,
          phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra

vars == <<globalEra, nodeLife, birthEra,
          batchState, batchOwner, batchMembers, minBirth, inserted,
          publishStamp, owed, acknowledged, batchRefs,
          enabledSlots, usable, slotSeq, activeCount, accessEra, ackCount,
          phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>

InitialEnabled ==
    CHOOSE ss \in SUBSET Slot : Cardinality(ss) = InitialSlots
Min2(x, y) == IF x <= y THEN x ELSE y
Max2(x, y) == IF x >= y THEN x ELSE y
SetMin(S) == CHOOSE x \in S : \A y \in S : x <= y

Init ==
    /\ globalEra = 1
    /\ nodeLife = [n \in Node |-> "free"]
    /\ birthEra = [n \in Node |-> 0]
    /\ batchState = [b \in Batch |-> "free"]
    /\ batchOwner = [b \in Batch |-> None]
    /\ batchMembers = [b \in Batch |-> {}]
    /\ minBirth = [b \in Batch |-> 0]
    /\ inserted = [b \in Batch |-> {}]
    /\ publishStamp = [b \in Batch |-> [s \in Slot |-> 0]]
    /\ owed = [b \in Batch |-> {}]
    /\ acknowledged = [b \in Batch |-> {}]
    /\ batchRefs = [b \in Batch |-> 0]
    /\ enabledSlots = InitialEnabled
    /\ usable = [s \in Slot |-> s \in InitialEnabled]
    /\ slotSeq = [s \in Slot |-> 0]
    /\ activeCount = [s \in Slot |-> 0]
    /\ accessEra = [s \in Slot |-> 0]
    /\ ackCount = [s \in Slot |-> 0]
    /\ phase = [c \in Client |-> "idle"]
    /\ chosenSlot = [c \in Client |-> None]
    /\ entryHandle = [c \in Client |-> 0]
    /\ held = [c \in Client |-> {}]
    /\ protectedSlot = [c \in Client |-> [b \in Batch |-> None]]
    /\ protectedEra = [c \in Client |-> [b \in Batch |-> 0]]

AdvanceEra ==
    /\ globalEra < MaxEra
    /\ globalEra' = globalEra + 1
    /\ UNCHANGED <<nodeLife, birthEra, batchState, batchOwner, batchMembers,
                   minBirth, inserted, publishStamp, owed, acknowledged,
                   batchRefs, enabledSlots, usable, slotSeq, activeCount,
                   accessEra, ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

Allocate(c, n) ==
    /\ c \in Client /\ nodeLife[n] = "free"
    /\ nodeLife' = [nodeLife EXCEPT ![n] = "live"]
    /\ birthEra' = [birthEra EXCEPT ![n] = globalEra]
    /\ UNCHANGED <<globalEra, batchState, batchOwner, batchMembers, minBirth,
                   inserted, publishStamp, owed, acknowledged, batchRefs,
                   enabledSlots, usable, slotSeq, activeCount, accessEra,
                   ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

OpenBatch(c, b) ==
    /\ batchState[b] = "free"
    /\ batchState' = [batchState EXCEPT ![b] = "open"]
    /\ batchOwner' = [batchOwner EXCEPT ![b] = c]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchMembers, minBirth,
                   inserted, publishStamp, owed, acknowledged, batchRefs,
                   enabledSlots, usable, slotSeq, activeCount, accessEra,
                   ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

AddNode(c, b, n) ==
    /\ batchState[b] = "open" /\ batchOwner[b] = c
    /\ nodeLife[n] = "live" /\ n \notin batchMembers[b]
    /\ batchMembers' = [batchMembers EXCEPT ![b] = @ \cup {n}]
    /\ minBirth' = [minBirth EXCEPT
         ![b] = IF @ = 0 THEN birthEra[n] ELSE Min2(@, birthEra[n])]
    /\ nodeLife' = [nodeLife EXCEPT ![n] = "retired"]
    /\ UNCHANGED <<globalEra, birthEra, batchState, batchOwner, inserted,
                   publishStamp, owed, acknowledged, batchRefs, enabledSlots,
                   usable, slotSeq, activeCount, accessEra, ackCount, phase,
                   chosenSlot, entryHandle, held, protectedSlot, protectedEra>>

SealBatch(c, b) ==
    /\ batchState[b] = "open" /\ batchOwner[b] = c
    /\ batchMembers[b] # {}
    /\ batchState' = [batchState EXCEPT ![b] = "publishing"]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchOwner, batchMembers,
                   minBirth, inserted, publishStamp, owed, acknowledged,
                   batchRefs, enabledSlots, usable, slotSeq, activeCount,
                   accessEra, ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

Enter(c, s) ==
    /\ phase[c] = "idle" /\ held[c] = {}
    /\ s \in enabledSlots /\ usable[s]
    /\ phase' = [phase EXCEPT ![c] = "active"]
    /\ chosenSlot' = [chosenSlot EXCEPT ![c] = s]
    /\ entryHandle' = [entryHandle EXCEPT ![c] = slotSeq[s]]
    /\ activeCount' = [activeCount EXCEPT ![s] = @ + 1]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, enabledSlots, usable, slotSeq,
                   accessEra, ackCount, held, protectedSlot, protectedEra>>

Touch(c, b) ==
    /\ phase[c] = "active"
    /\ batchState[b] \in {"open", "publishing", "published"}
    /\ batchMembers[b] # {}
    /\ LET s == chosenSlot[c] IN
       /\ s \in Slot
       /\ accessEra' = [accessEra EXCEPT ![s] = Max2(@, minBirth[b])]
       /\ held' = [held EXCEPT ![c] = @ \cup {b}]
       /\ protectedSlot' = [protectedSlot EXCEPT ![c][b] = s]
       /\ protectedEra' = [protectedEra EXCEPT
                              ![c][b] = Max2(@, minBirth[b])]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, enabledSlots, usable, slotSeq,
                   activeCount, ackCount, phase, chosenSlot, entryHandle>>

Release(c, b) ==
    /\ b \in held[c]
    /\ held' = [held EXCEPT ![c] = @ \ {b}]
    /\ protectedSlot' = [protectedSlot EXCEPT ![c][b] = None]
    /\ protectedEra' = [protectedEra EXCEPT ![c][b] = 0]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, enabledSlots, usable, slotSeq,
                   activeCount, accessEra, ackCount, phase, chosenSlot,
                   entryHandle>>

Relevant(b, s) ==
    /\ s \in enabledSlots /\ usable[s]
    /\ activeCount[s] > 0
    /\ accessEra[s] >= minBirth[b]

Entrants(s) ==
    {c \in Client : /\ phase[c] \in {"active", "stalled"}
                     /\ chosenSlot[c] = s}

PublishSlot(c, b, s) ==
    /\ batchState[b] = "publishing" /\ batchOwner[b] = c
    /\ s \notin inserted[b] /\ Relevant(b, s)
    /\ LET captured == Entrants(s) IN
       /\ slotSeq' = [slotSeq EXCEPT ![s] = @ + 1]
       /\ inserted' = [inserted EXCEPT ![b] = @ \cup {s}]
       /\ publishStamp' = [publishStamp EXCEPT ![b][s] = slotSeq[s] + 1]
       /\ owed' = [owed EXCEPT ![b] = @ \cup captured]
       /\ batchRefs' = [batchRefs EXCEPT
                           ![b] = Cardinality((owed[b] \cup captured)
                                              \ acknowledged[b])]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, acknowledged, enabledSlots, usable,
                   activeCount, accessEra, ackCount, phase, chosenSlot,
                   entryHandle, held, protectedSlot, protectedEra>>

CanSkip(b, s) ==
    \/ ~usable[s]
    \/ activeCount[s] = 0
    \/ accessEra[s] < minBirth[b]

FinishPublish(c, b) ==
    /\ batchState[b] = "publishing" /\ batchOwner[b] = c
    /\ \A s \in enabledSlots : s \in inserted[b] \/ CanSkip(b, s)
    /\ batchState' = [batchState EXCEPT ![b] = "published"]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchOwner, batchMembers,
                   minBirth, inserted, publishStamp, owed, acknowledged,
                   batchRefs, enabledSlots, usable, slotSeq, activeCount,
                   accessEra, ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

BeginLeave(c) ==
    /\ phase[c] = "active" /\ held[c] = {}
    /\ LET s == chosenSlot[c] IN
       /\ s \in Slot
       /\ activeCount' = [activeCount EXCEPT ![s] = @ - 1]
    /\ phase' = [phase EXCEPT ![c] = "leaving"]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, enabledSlots, usable, slotSeq,
                   accessEra, ackCount, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

Acknowledge(c, b) ==
    /\ phase[c] = "leaving"
    /\ c \in owed[b] \ acknowledged[b]
    /\ acknowledged' = [acknowledged EXCEPT ![b] = @ \cup {c}]
    /\ batchRefs' = [batchRefs EXCEPT ![b] = @ - 1]
    /\ ackCount' = [ackCount EXCEPT ![chosenSlot[c]] = @ + 1]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   enabledSlots, usable, slotSeq, activeCount, accessEra,
                   phase, chosenSlot, entryHandle, held, protectedSlot,
                   protectedEra>>

FinishLeave(c) ==
    /\ phase[c] = "leaving"
    /\ \A b \in Batch : c \notin owed[b] \ acknowledged[b]
    /\ phase' = [phase EXCEPT ![c] = "idle"]
    /\ chosenSlot' = [chosenSlot EXCEPT ![c] = None]
    /\ entryHandle' = [entryHandle EXCEPT ![c] = 0]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, enabledSlots, usable, slotSeq,
                   activeCount, accessEra, ackCount, held, protectedSlot,
                   protectedEra>>

Stall(c) ==
    /\ phase[c] = "active"
    /\ phase' = [phase EXCEPT ![c] = "stalled"]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, enabledSlots, usable, slotSeq,
                   activeCount, accessEra, ackCount, chosenSlot, entryHandle,
                   held, protectedSlot, protectedEra>>

MarkUnusable(s) ==
    /\ s \in enabledSlots /\ usable[s]
    /\ activeCount[s] > 0 /\ ackCount[s] >= AckLimit
    /\ \A c \in Client : chosenSlot[c] = s => phase[c] = "stalled"
    /\ usable' = [usable EXCEPT ![s] = FALSE]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, enabledSlots, slotSeq, activeCount,
                   accessEra, ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

GrowDirectory(s) ==
    /\ s \in Slot \ enabledSlots
    /\ \A old \in enabledSlots : ~usable[old]
    /\ enabledSlots' = enabledSlots \cup {s}
    /\ usable' = [usable EXCEPT ![s] = TRUE]
    /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner,
                   batchMembers, minBirth, inserted, publishStamp, owed,
                   acknowledged, batchRefs, slotSeq, activeCount, accessEra,
                   ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

Reclaim(b) ==
    /\ batchState[b] = "published" /\ batchRefs[b] = 0
    /\ \A c \in Client : b \notin held[c]
    /\ batchState' = [batchState EXCEPT ![b] = "reclaimed"]
    /\ nodeLife' = [n \in Node |->
         IF n \in batchMembers[b] THEN "reclaimed" ELSE nodeLife[n]]
    /\ UNCHANGED <<globalEra, birthEra, batchOwner, batchMembers, minBirth,
                   inserted, publishStamp, owed, acknowledged, batchRefs,
                   enabledSlots, usable, slotSeq, activeCount, accessEra,
                   ackCount, phase, chosenSlot, entryHandle, held,
                   protectedSlot, protectedEra>>

Next ==
    \/ AdvanceEra
    \/ \E c \in Client, n \in Node : Allocate(c, n)
    \/ \E c \in Client, b \in Batch : OpenBatch(c, b) \/ SealBatch(c, b)
                                      \/ Touch(c, b) \/ Release(c, b)
    \/ \E c \in Client, b \in Batch, n \in Node : AddNode(c, b, n)
    \/ \E c \in Client, s \in Slot : Enter(c, s)
    \/ \E c \in Client, b \in Batch, s \in Slot : PublishSlot(c, b, s)
    \/ \E c \in Client, b \in Batch : FinishPublish(c, b)
    \/ \E c \in Client : BeginLeave(c) \/ FinishLeave(c) \/ Stall(c)
    \/ \E c \in Client, b \in Batch : Acknowledge(c, b)
    \/ \E s \in Slot : MarkUnusable(s) \/ GrowDirectory(s)
    \/ \E b \in Batch : Reclaim(b)

PublishContinue(c, b) ==
    \/ \E s \in Slot : PublishSlot(c, b, s)
    \/ FinishPublish(c, b)
LeaveContinue(c) ==
    \/ \E b \in Batch : Acknowledge(c, b)
    \/ FinishLeave(c)
GrowthContinue == \E s \in Slot : GrowDirectory(s)

Fairness ==
    /\ \A c \in Client, b \in Batch : WF_vars(PublishContinue(c, b))
    /\ \A c \in Client : WF_vars(LeaveContinue(c))
    /\ WF_vars(GrowthContinue)
    /\ \A b \in Batch : WF_vars(Reclaim(b))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
    /\ globalEra \in 1..MaxEra
    /\ nodeLife \in [Node -> NodeLife]
    /\ birthEra \in [Node -> 0..MaxEra]
    /\ batchState \in [Batch -> BatchLife]
    /\ batchOwner \in [Batch -> MaybeClient]
    /\ batchMembers \in [Batch -> SUBSET Node]
    /\ minBirth \in [Batch -> 0..MaxEra]
    /\ inserted \in [Batch -> SUBSET Slot]
    /\ publishStamp \in [Batch -> [Slot -> Nat]]
    /\ owed \in [Batch -> SUBSET Client]
    /\ acknowledged \in [Batch -> SUBSET Client]
    /\ batchRefs \in [Batch -> Nat]
    /\ enabledSlots \in SUBSET Slot
    /\ usable \in [Slot -> BOOLEAN]
    /\ slotSeq \in [Slot -> Nat]
    /\ activeCount \in [Slot -> Nat]
    /\ accessEra \in [Slot -> 0..MaxEra]
    /\ ackCount \in [Slot -> Nat]
    /\ phase \in [Client -> ClientPhase]
    /\ chosenSlot \in [Client -> MaybeSlot]
    /\ entryHandle \in [Client -> Nat]
    /\ held \in [Client -> SUBSET Batch]
    /\ protectedSlot \in [Client -> [Batch -> MaybeSlot]]
    /\ protectedEra \in [Client -> [Batch -> 0..MaxEra]]

ReferenceExact ==
    \A b \in Batch : batchRefs[b] = Cardinality(owed[b] \ acknowledged[b])

ProtectionSafe ==
    \A c \in Client, b \in Batch :
      /\ b \in held[c] =>
           /\ batchState[b] # "reclaimed"
           /\ protectedSlot[c][b] \in Slot
           /\ protectedEra[c][b] >= minBirth[b]
           /\ accessEra[protectedSlot[c][b]] >= protectedEra[c][b]
      /\ b \notin held[c] =>
           /\ protectedSlot[c][b] = None
           /\ protectedEra[c][b] = 0

LifecycleSafe ==
    /\ \A n \in Node :
         /\ nodeLife[n] = "free" => birthEra[n] = 0
         /\ nodeLife[n] # "free" => birthEra[n] \in 1..globalEra
         /\ nodeLife[n] = "reclaimed" =>
              \A c \in Client, b \in Batch :
                n \in batchMembers[b] => b \notin held[c]
    /\ \A b \in Batch :
         /\ acknowledged[b] \subseteq owed[b]
         /\ batchState[b] = "free" =>
              /\ batchMembers[b] = {} /\ minBirth[b] = 0
         /\ batchMembers[b] # {} =>
              minBirth[b] = SetMin({birthEra[n] : n \in batchMembers[b]})
         /\ batchState[b] = "reclaimed" => batchRefs[b] = 0

DirectorySafe ==
    /\ InitialEnabled \subseteq enabledSlots
    /\ \A s \in enabledSlots :
         ~usable[s] =>
           /\ ackCount[s] >= AckLimit
           /\ \A c \in Client : chosenSlot[c] = s => phase[c] = "stalled"
    /\ \A s \in Slot : activeCount[s] =
         Cardinality({c \in Client :
            /\ chosenSlot[c] = s
           /\ phase[c] \in {"active", "stalled"}})
    /\ \A c \in Client :
         phase[c] # "idle" => entryHandle[c] <= slotSeq[chosenSlot[c]]
    /\ \A b \in Batch :
         \A s \in inserted[b] :
           /\ s \in enabledSlots
           /\ publishStamp[b][s] \in 1..slotSeq[s]

Safety ==
    TypeOK /\ ReferenceExact /\ ProtectionSafe /\ LifecycleSafe /\ DirectorySafe

StateConstraint ==
    /\ \A s \in Slot : slotSeq[s] <= Cardinality(Batch)
    /\ \A s \in Slot : ackCount[s] <= Cardinality(Client) * Cardinality(Batch)

Liveness ==
    /\ \A c \in Client, b \in Batch :
         batchState[b] = "publishing" /\ batchOwner[b] = c
           ~> batchState[b] \in {"published", "reclaimed"}
    /\ \A c \in Client :
         phase[c] = "leaving" ~> phase[c] = "idle"
    /\ \A b \in Batch :
         [](/\ batchState[b] = "published" /\ batchRefs[b] = 0
            /\ <>[](\A c \in Client : b \notin held[c])
            => <>(batchState[b] = "reclaimed"))

=============================================================================
