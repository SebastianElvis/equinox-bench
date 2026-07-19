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

InitialEnabled ==
    CHOOSE ss \in SUBSET Slot : Cardinality(ss) = InitialSlots
Min2(x, y) == IF x <= y THEN x ELSE y
Max2(x, y) == IF x >= y THEN x ELSE y
SetMin(S) == CHOOSE x \in S : \A y \in S : x <= y

UnfairActors == {"environment"}
Publishers == {<<"publisher", c, b>> : c \in Client, b \in Batch}
Leavers == {<<"leaver", c>> : c \in Client}
Growers == {"grower"}
Reclaimers == {<<"reclaimer", b>> : b \in Batch}

(* --algorithm SharedSlotReclamation {
variables globalEra = 1,
          nodeLife = [n \in Node |-> "free"],
          birthEra = [n \in Node |-> 0],
          batchState = [b \in Batch |-> "free"],
          batchOwner = [b \in Batch |-> None],
          batchMembers = [b \in Batch |-> {}],
          minBirth = [b \in Batch |-> 0],
          inserted = [b \in Batch |-> {}],
          publishStamp = [b \in Batch |-> [s \in Slot |-> 0]],
          owed = [b \in Batch |-> {}],
          acknowledged = [b \in Batch |-> {}],
          batchRefs = [b \in Batch |-> 0],
          enabledSlots = InitialEnabled,
          usable = [s \in Slot |-> s \in InitialEnabled],
          slotSeq = [s \in Slot |-> 0],
          activeCount = [s \in Slot |-> 0],
          accessEra = [s \in Slot |-> 0],
          ackCount = [s \in Slot |-> 0],
          phase = [c \in Client |-> "idle"],
          chosenSlot = [c \in Client |-> None],
          entryHandle = [c \in Client |-> 0],
          held = [c \in Client |-> {}],
          protectedSlot = [c \in Client |-> [b \in Batch |-> None]],
          protectedEra = [c \in Client |-> [b \in Batch |-> 0]];

define {
  Relevant(b, s) ==
      /\ s \in enabledSlots /\ usable[s]
      /\ activeCount[s] > 0
      /\ accessEra[s] >= minBirth[b]
  Entrants(s) ==
      {c \in Client : /\ phase[c] \in {"active", "stalled"}
                       /\ chosenSlot[c] = s}
  CanSkip(b, s) ==
      \/ ~usable[s]
      \/ activeCount[s] = 0
      \/ accessEra[s] < minBirth[b]
}

process (Environment = "environment") {
EnvironmentLoop:
  while (TRUE) {
    either {
      await globalEra < MaxEra;
      globalEra := globalEra + 1;
    } or {
      with (c \in Client, n \in Node) {
        await nodeLife[n] = "free";
        nodeLife[n] := "live";
        birthEra[n] := globalEra;
      };
    } or {
      with (c \in Client, b \in Batch) {
        await batchState[b] = "free";
        batchState[b] := "open";
        batchOwner[b] := c;
      };
    } or {
      with (c \in Client, b \in Batch, n \in Node) {
        await batchState[b] = "open" /\ batchOwner[b] = c
              /\ nodeLife[n] = "live" /\ n \notin batchMembers[b];
        batchMembers[b] := batchMembers[b] \cup {n};
        minBirth[b] :=
          IF minBirth[b] = 0 THEN birthEra[n]
          ELSE Min2(minBirth[b], birthEra[n]);
        nodeLife[n] := "retired";
      };
    } or {
      with (c \in Client, b \in Batch) {
        await batchState[b] = "open" /\ batchOwner[b] = c
              /\ batchMembers[b] # {};
        batchState[b] := "publishing";
      };
    } or {
      with (c \in Client, s \in Slot) {
        await phase[c] = "idle" /\ held[c] = {}
              /\ s \in enabledSlots /\ usable[s];
        phase[c] := "active";
        chosenSlot[c] := s;
        entryHandle[c] := slotSeq[s];
        activeCount[s] := activeCount[s] + 1;
      };
    } or {
      with (c \in Client, b \in Batch) {
        await phase[c] = "active"
              /\ batchState[b] \in {"open", "publishing", "published"}
              /\ batchMembers[b] # {};
        with (s = chosenSlot[c]) {
          await s \in Slot;
          accessEra[s] := Max2(accessEra[s], minBirth[b]);
          held[c] := held[c] \cup {b};
          protectedSlot[c][b] := s;
          protectedEra[c][b] :=
            Max2(protectedEra[c][b], minBirth[b]);
        };
      };
    } or {
      with (c \in Client, b \in Batch) {
        await b \in held[c];
        held[c] := held[c] \ {b};
        protectedSlot[c][b] := None;
        protectedEra[c][b] := 0;
      };
    } or {
      with (c \in Client) {
        await phase[c] = "active" /\ held[c] = {};
        with (s = chosenSlot[c]) {
          await s \in Slot;
          activeCount[s] := activeCount[s] - 1;
        };
        phase[c] := "leaving";
      };
    } or {
      with (c \in Client) {
        await phase[c] = "active";
        phase[c] := "stalled";
      };
    } or {
      with (s \in Slot) {
        await s \in enabledSlots /\ usable[s]
              /\ activeCount[s] > 0 /\ ackCount[s] >= AckLimit
              /\ \A c \in Client :
                   chosenSlot[c] = s => phase[c] = "stalled";
        usable[s] := FALSE;
      };
    };
  };
}

fair process (Publisher \in Publishers) {
PublishLoop:
  while (TRUE) {
    either {
      with (s \in Slot) {
        await batchState[self[3]] = "publishing"
              /\ batchOwner[self[3]] = self[2]
              /\ s \notin inserted[self[3]]
              /\ Relevant(self[3], s);
        with (captured = Entrants(s)) {
          slotSeq[s] := slotSeq[s] + 1;
          inserted[self[3]] := inserted[self[3]] \cup {s};
          publishStamp[self[3]][s] := slotSeq[s];
          owed[self[3]] := owed[self[3]] \cup captured;
          batchRefs[self[3]] :=
            Cardinality((owed[self[3]] \cup captured)
                         \ acknowledged[self[3]]);
        };
      };
    } or {
      await batchState[self[3]] = "publishing"
            /\ batchOwner[self[3]] = self[2]
            /\ \A s \in enabledSlots :
                 s \in inserted[self[3]] \/ CanSkip(self[3], s);
      batchState[self[3]] := "published";
    };
  };
}

fair process (Leaver \in Leavers) {
LeaveLoop:
  while (TRUE) {
    either {
      with (b \in Batch) {
        await phase[self[2]] = "leaving"
              /\ self[2] \in owed[b] \ acknowledged[b];
        acknowledged[b] := acknowledged[b] \cup {self[2]};
        batchRefs[b] := batchRefs[b] - 1;
        ackCount[chosenSlot[self[2]]] :=
          ackCount[chosenSlot[self[2]]] + 1;
      };
    } or {
      await phase[self[2]] = "leaving"
            /\ \A b \in Batch :
                 self[2] \notin owed[b] \ acknowledged[b];
      phase[self[2]] := "idle";
      chosenSlot[self[2]] := None;
      entryHandle[self[2]] := 0;
    };
  };
}

fair process (Grower = "grower") {
GrowLoop:
  while (TRUE) {
    with (s \in Slot) {
      await s \notin enabledSlots
            /\ \A old \in enabledSlots : ~usable[old];
      enabledSlots := enabledSlots \cup {s};
      usable[s] := TRUE;
    };
  };
}

fair process (Reclaimer \in Reclaimers) {
ReclaimLoop:
  while (TRUE) {
    await batchState[self[2]] = "published"
          /\ batchRefs[self[2]] = 0
          /\ \A c \in Client : self[2] \notin held[c];
    batchState[self[2]] := "reclaimed";
    nodeLife :=
      [n \in Node |->
         IF n \in batchMembers[self[2]]
         THEN "reclaimed" ELSE nodeLife[n]];
  };
}
} *)

\* BEGIN TRANSLATION
VARIABLES globalEra, nodeLife, birthEra, batchState, batchOwner, batchMembers, 
          minBirth, inserted, publishStamp, owed, acknowledged, batchRefs, 
          enabledSlots, usable, slotSeq, activeCount, accessEra, ackCount, 
          phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra

(* define statement *)
Relevant(b, s) ==
    /\ s \in enabledSlots /\ usable[s]
    /\ activeCount[s] > 0
    /\ accessEra[s] >= minBirth[b]
Entrants(s) ==
    {c \in Client : /\ phase[c] \in {"active", "stalled"}
                     /\ chosenSlot[c] = s}
CanSkip(b, s) ==
    \/ ~usable[s]
    \/ activeCount[s] = 0
    \/ accessEra[s] < minBirth[b]


vars == << globalEra, nodeLife, birthEra, batchState, batchOwner, 
           batchMembers, minBirth, inserted, publishStamp, owed, acknowledged, 
           batchRefs, enabledSlots, usable, slotSeq, activeCount, accessEra, 
           ackCount, phase, chosenSlot, entryHandle, held, protectedSlot, 
           protectedEra >>

ProcSet == {"environment"} \cup (Publishers) \cup (Leavers) \cup {"grower"} \cup (Reclaimers)

Init == (* Global variables *)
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

Environment == /\ \/ /\ globalEra < MaxEra
                     /\ globalEra' = globalEra + 1
                     /\ UNCHANGED <<nodeLife, birthEra, batchState, batchOwner, batchMembers, minBirth, usable, activeCount, accessEra, phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
                  \/ /\ \E c \in Client:
                          \E n \in Node:
                            /\ nodeLife[n] = "free"
                            /\ nodeLife' = [nodeLife EXCEPT ![n] = "live"]
                            /\ birthEra' = [birthEra EXCEPT ![n] = globalEra]
                     /\ UNCHANGED <<globalEra, batchState, batchOwner, batchMembers, minBirth, usable, activeCount, accessEra, phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
                  \/ /\ \E c \in Client:
                          \E b \in Batch:
                            /\ batchState[b] = "free"
                            /\ batchState' = [batchState EXCEPT ![b] = "open"]
                            /\ batchOwner' = [batchOwner EXCEPT ![b] = c]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchMembers, minBirth, usable, activeCount, accessEra, phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
                  \/ /\ \E c \in Client:
                          \E b \in Batch:
                            \E n \in Node:
                              /\ batchState[b] = "open" /\ batchOwner[b] = c
                                 /\ nodeLife[n] = "live" /\ n \notin batchMembers[b]
                              /\ batchMembers' = [batchMembers EXCEPT ![b] = batchMembers[b] \cup {n}]
                              /\ minBirth' = [minBirth EXCEPT ![b] = IF minBirth[b] = 0 THEN birthEra[n]
                                                                     ELSE Min2(minBirth[b], birthEra[n])]
                              /\ nodeLife' = [nodeLife EXCEPT ![n] = "retired"]
                     /\ UNCHANGED <<globalEra, birthEra, batchState, batchOwner, usable, activeCount, accessEra, phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
                  \/ /\ \E c \in Client:
                          \E b \in Batch:
                            /\ batchState[b] = "open" /\ batchOwner[b] = c
                               /\ batchMembers[b] # {}
                            /\ batchState' = [batchState EXCEPT ![b] = "publishing"]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchOwner, batchMembers, minBirth, usable, activeCount, accessEra, phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
                  \/ /\ \E c \in Client:
                          \E s \in Slot:
                            /\ phase[c] = "idle" /\ held[c] = {}
                               /\ s \in enabledSlots /\ usable[s]
                            /\ phase' = [phase EXCEPT ![c] = "active"]
                            /\ chosenSlot' = [chosenSlot EXCEPT ![c] = s]
                            /\ entryHandle' = [entryHandle EXCEPT ![c] = slotSeq[s]]
                            /\ activeCount' = [activeCount EXCEPT ![s] = activeCount[s] + 1]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner, batchMembers, minBirth, usable, accessEra, held, protectedSlot, protectedEra>>
                  \/ /\ \E c \in Client:
                          \E b \in Batch:
                            /\ phase[c] = "active"
                               /\ batchState[b] \in {"open", "publishing", "published"}
                               /\ batchMembers[b] # {}
                            /\ LET s == chosenSlot[c] IN
                                 /\ s \in Slot
                                 /\ accessEra' = [accessEra EXCEPT ![s] = Max2(accessEra[s], minBirth[b])]
                                 /\ held' = [held EXCEPT ![c] = held[c] \cup {b}]
                                 /\ protectedSlot' = [protectedSlot EXCEPT ![c][b] = s]
                                 /\ protectedEra' = [protectedEra EXCEPT ![c][b] = Max2(protectedEra[c][b], minBirth[b])]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner, batchMembers, minBirth, usable, activeCount, phase, chosenSlot, entryHandle>>
                  \/ /\ \E c \in Client:
                          \E b \in Batch:
                            /\ b \in held[c]
                            /\ held' = [held EXCEPT ![c] = held[c] \ {b}]
                            /\ protectedSlot' = [protectedSlot EXCEPT ![c][b] = None]
                            /\ protectedEra' = [protectedEra EXCEPT ![c][b] = 0]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner, batchMembers, minBirth, usable, activeCount, accessEra, phase, chosenSlot, entryHandle>>
                  \/ /\ \E c \in Client:
                          /\ phase[c] = "active" /\ held[c] = {}
                          /\ LET s == chosenSlot[c] IN
                               /\ s \in Slot
                               /\ activeCount' = [activeCount EXCEPT ![s] = activeCount[s] - 1]
                          /\ phase' = [phase EXCEPT ![c] = "leaving"]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner, batchMembers, minBirth, usable, accessEra, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
                  \/ /\ \E c \in Client:
                          /\ phase[c] = "active"
                          /\ phase' = [phase EXCEPT ![c] = "stalled"]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner, batchMembers, minBirth, usable, activeCount, accessEra, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
                  \/ /\ \E s \in Slot:
                          /\ s \in enabledSlots /\ usable[s]
                             /\ activeCount[s] > 0 /\ ackCount[s] >= AckLimit
                             /\ \A c \in Client :
                                  chosenSlot[c] = s => phase[c] = "stalled"
                          /\ usable' = [usable EXCEPT ![s] = FALSE]
                     /\ UNCHANGED <<globalEra, nodeLife, birthEra, batchState, batchOwner, batchMembers, minBirth, activeCount, accessEra, phase, chosenSlot, entryHandle, held, protectedSlot, protectedEra>>
               /\ UNCHANGED << inserted, publishStamp, owed, acknowledged, 
                               batchRefs, enabledSlots, slotSeq, ackCount >>

Publisher(self) == /\ \/ /\ \E s \in Slot:
                              /\ batchState[self[3]] = "publishing"
                                 /\ batchOwner[self[3]] = self[2]
                                 /\ s \notin inserted[self[3]]
                                 /\ Relevant(self[3], s)
                              /\ LET captured == Entrants(s) IN
                                   /\ slotSeq' = [slotSeq EXCEPT ![s] = slotSeq[s] + 1]
                                   /\ inserted' = [inserted EXCEPT ![self[3]] = inserted[self[3]] \cup {s}]
                                   /\ publishStamp' = [publishStamp EXCEPT ![self[3]][s] = slotSeq'[s]]
                                   /\ owed' = [owed EXCEPT ![self[3]] = owed[self[3]] \cup captured]
                                   /\ batchRefs' = [batchRefs EXCEPT ![self[3]] = Cardinality((owed'[self[3]] \cup captured)
                                                                                               \ acknowledged[self[3]])]
                         /\ UNCHANGED batchState
                      \/ /\ batchState[self[3]] = "publishing"
                            /\ batchOwner[self[3]] = self[2]
                            /\ \A s \in enabledSlots :
                                 s \in inserted[self[3]] \/ CanSkip(self[3], s)
                         /\ batchState' = [batchState EXCEPT ![self[3]] = "published"]
                         /\ UNCHANGED <<inserted, publishStamp, owed, batchRefs, slotSeq>>
                   /\ UNCHANGED << globalEra, nodeLife, birthEra, batchOwner, 
                                   batchMembers, minBirth, acknowledged, 
                                   enabledSlots, usable, activeCount, 
                                   accessEra, ackCount, phase, chosenSlot, 
                                   entryHandle, held, protectedSlot, 
                                   protectedEra >>

Leaver(self) == /\ \/ /\ \E b \in Batch:
                           /\ phase[self[2]] = "leaving"
                              /\ self[2] \in owed[b] \ acknowledged[b]
                           /\ acknowledged' = [acknowledged EXCEPT ![b] = acknowledged[b] \cup {self[2]}]
                           /\ batchRefs' = [batchRefs EXCEPT ![b] = batchRefs[b] - 1]
                           /\ ackCount' = [ackCount EXCEPT ![chosenSlot[self[2]]] = ackCount[chosenSlot[self[2]]] + 1]
                      /\ UNCHANGED <<phase, chosenSlot, entryHandle>>
                   \/ /\ phase[self[2]] = "leaving"
                         /\ \A b \in Batch :
                              self[2] \notin owed[b] \ acknowledged[b]
                      /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                      /\ chosenSlot' = [chosenSlot EXCEPT ![self[2]] = None]
                      /\ entryHandle' = [entryHandle EXCEPT ![self[2]] = 0]
                      /\ UNCHANGED <<acknowledged, batchRefs, ackCount>>
                /\ UNCHANGED << globalEra, nodeLife, birthEra, batchState, 
                                batchOwner, batchMembers, minBirth, inserted, 
                                publishStamp, owed, enabledSlots, usable, 
                                slotSeq, activeCount, accessEra, held, 
                                protectedSlot, protectedEra >>

Grower == /\ \E s \in Slot:
               /\ s \notin enabledSlots
                  /\ \A old \in enabledSlots : ~usable[old]
               /\ enabledSlots' = (enabledSlots \cup {s})
               /\ usable' = [usable EXCEPT ![s] = TRUE]
          /\ UNCHANGED << globalEra, nodeLife, birthEra, batchState, 
                          batchOwner, batchMembers, minBirth, inserted, 
                          publishStamp, owed, acknowledged, batchRefs, slotSeq, 
                          activeCount, accessEra, ackCount, phase, chosenSlot, 
                          entryHandle, held, protectedSlot, protectedEra >>

Reclaimer(self) == /\ batchState[self[2]] = "published"
                      /\ batchRefs[self[2]] = 0
                      /\ \A c \in Client : self[2] \notin held[c]
                   /\ batchState' = [batchState EXCEPT ![self[2]] = "reclaimed"]
                   /\ nodeLife' = [n \in Node |->
                                     IF n \in batchMembers[self[2]]
                                     THEN "reclaimed" ELSE nodeLife[n]]
                   /\ UNCHANGED << globalEra, birthEra, batchOwner, 
                                   batchMembers, minBirth, inserted, 
                                   publishStamp, owed, acknowledged, batchRefs, 
                                   enabledSlots, usable, slotSeq, activeCount, 
                                   accessEra, ackCount, phase, chosenSlot, 
                                   entryHandle, held, protectedSlot, 
                                   protectedEra >>

Next == Environment \/ Grower
           \/ (\E self \in Publishers: Publisher(self))
           \/ (\E self \in Leavers: Leaver(self))
           \/ (\E self \in Reclaimers: Reclaimer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Publishers : WF_vars(Publisher(self))
        /\ \A self \in Leavers : WF_vars(Leaver(self))
        /\ WF_vars(Grower)
        /\ \A self \in Reclaimers : WF_vars(Reclaimer(self))

\* END TRANSLATION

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
    \A b \in Batch :
      batchRefs[b] = Cardinality(owed[b] \ acknowledged[b])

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
           /\ \A c \in Client :
                chosenSlot[c] = s => phase[c] = "stalled"
    /\ \A s \in Slot :
         activeCount[s] =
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

StateConstraint ==
    /\ \A s \in Slot : slotSeq[s] <= Cardinality(Batch)
    /\ \A s \in Slot :
         ackCount[s] <= Cardinality(Client) * Cardinality(Batch)

=============================================================================
