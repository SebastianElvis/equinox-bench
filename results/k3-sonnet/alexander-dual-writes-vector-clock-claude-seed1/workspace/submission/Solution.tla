---------------------------- MODULE Solution ----------------------------
(* Two or more clients each write their own identifier to two independent  *)
(* storage services (Database and Cache).  Every client finishes its       *)
(* database write/ack before starting its cache write, but the database   *)
(* and cache each have an independent FIFO inbox, so the two storages can  *)
(* end up disagreeing about which client "won" -- the classic dual-write   *)
(* race.                                                                    *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Clients, Database, Cache, Null, Ack

ASSUME Database # Cache
ASSUME Null \notin Clients /\ Ack \notin Clients
ASSUME Database \notin Clients /\ Cache \notin Clients

\* The set of storage identifiers.
O4 == {Database, Cache}

\* Every process id: clients and the two storages.
ProcSet == Clients \cup O4

Values == Clients \cup {Ack}

ZeroClock == [h \in ProcSet |-> 0]

\* Pointwise maximum of two scalars, used to merge vector clocks.
O7(a, b) == IF a >= b THEN a ELSE b

\* Increment the `host` component of `clock`.
O6(clock, host) == [clock EXCEPT ![host] = clock[host] + 1]
inc(clock, host) == O6(clock, host)

\* Pointwise maximum of two vector clocks with the same domain.
O8(clockA, clockB) == [h \in DOMAIN clockA |-> O7(clockA[h], clockB[h])]
merge(clockA, clockB) == O8(clockA, clockB)

VARIABLES
  V3,   \* per-host FIFO inbox: V3[h] is a sequence of messages addressed to h
  V4,   \* trace: the host that acted most recently (init: the zero clock)
  V2,   \* trace: that host's control label after the step (init: Null)
  V1,   \* trace: the JSON-style form of that host's updated local clock
  V7,   \* per-client slot holding the last message the client received
  V10,  \* per-storage count of messages received so far
  V6,   \* per-client local vector clock
  V11,  \* per-storage current stored value
  V8,   \* per-storage local vector clock
  V9,   \* per-storage slot holding the last message the storage received
  V5    \* control label (program counter) for every client and storage

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

Init ==
  /\ V3 = [h \in ProcSet |-> <<>>]
  /\ V5 = [h \in ProcSet |-> IF h \in Clients THEN "sendDB" ELSE "recv"]
  /\ V6 = [c \in Clients |-> ZeroClock]
  /\ V7 = [c \in Clients |-> Null]
  /\ V8 = [s \in O4 |-> ZeroClock]
  /\ V9 = [s \in O4 |-> Null]
  /\ V10 = [s \in O4 |-> 0]
  /\ V11 = [s \in O4 |-> Null]
  /\ V4 = ZeroClock
  /\ V2 = Null
  /\ V1 = Null

\* First client step: send the client's own identifier to Database.
SendDatabase(self) ==
  /\ self \in Clients
  /\ V5[self] = "sendDB"
  /\ LET newClock == O6(V6[self], self)
         msg == [dest |-> Database, source |-> self, clock |-> newClock, value |-> self]
     IN
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ V3' = [V3 EXCEPT ![Database] = Append(@, msg)]
       /\ V5' = [V5 EXCEPT ![self] = "waitDBAck"]
       /\ V4' = self
       /\ V2' = V5'[self]
       /\ V1' = newClock
  /\ UNCHANGED <<V7, V10, V8, V11, V9>>

A6(self) == SendDatabase(self)

\* Receive the database acknowledgement, then move on to the cache write.
A2(self) ==
  /\ self \in Clients
  /\ V5[self] = "waitDBAck"
  /\ V3[self] # <<>>
  /\ LET msg == Head(V3[self])
         newClock == O8(O6(V6[self], self), msg.clock)
     IN
       /\ msg.value = Ack
       /\ msg.source = Database
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V7' = [V7 EXCEPT ![self] = msg]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ V5' = [V5 EXCEPT ![self] = "sendCache"]
       /\ V4' = self
       /\ V2' = V5'[self]
       /\ V1' = newClock
  /\ UNCHANGED <<V10, V8, V11, V9>>

\* Send the client's own identifier to Cache.
A5(self) ==
  /\ self \in Clients
  /\ V5[self] = "sendCache"
  /\ LET newClock == O6(V6[self], self)
         msg == [dest |-> Cache, source |-> self, clock |-> newClock, value |-> self]
     IN
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ V3' = [V3 EXCEPT ![Cache] = Append(@, msg)]
       /\ V5' = [V5 EXCEPT ![self] = "waitCacheAck"]
       /\ V4' = self
       /\ V2' = V5'[self]
       /\ V1' = newClock
  /\ UNCHANGED <<V7, V10, V8, V11, V9>>

\* Receive the cache acknowledgement; the client is now done.
A1(self) ==
  /\ self \in Clients
  /\ V5[self] = "waitCacheAck"
  /\ V3[self] # <<>>
  /\ LET msg == Head(V3[self])
         newClock == O8(O6(V6[self], self), msg.clock)
     IN
       /\ msg.value = Ack
       /\ msg.source = Cache
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V7' = [V7 EXCEPT ![self] = msg]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ V5' = [V5 EXCEPT ![self] = "done"]
       /\ V4' = self
       /\ V2' = V5'[self]
       /\ V1' = newClock
  /\ UNCHANGED <<V10, V8, V11, V9>>

A8(self) == A6(self) \/ A2(self) \/ A5(self) \/ A1(self)

\* A storage receives the message at the head of its inbox.
A3(self) ==
  /\ self \in O4
  /\ V5[self] = "recv"
  /\ V3[self] # <<>>
  /\ LET msg == Head(V3[self])
         newClock == O8(O6(V8[self], self), msg.clock)
     IN
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V9' = [V9 EXCEPT ![self] = msg]
       /\ V11' = [V11 EXCEPT ![self] = msg.value]
       /\ V10' = [V10 EXCEPT ![self] = V10[self] + 1]
       /\ V8' = [V8 EXCEPT ![self] = newClock]
       /\ V5' = [V5 EXCEPT ![self] = "ack"]
       /\ V4' = self
       /\ V2' = V5'[self]
       /\ V1' = newClock
  /\ UNCHANGED <<V6, V7>>

\* A storage acknowledges the message it just received, then either waits
\* for another message or, once it has received two, becomes done.
A4(self) ==
  /\ self \in O4
  /\ V5[self] = "ack"
  /\ LET newClock == O6(V8[self], self)
         msg == [dest |-> V9[self].source, source |-> self, clock |-> newClock, value |-> Ack]
     IN
       /\ V8' = [V8 EXCEPT ![self] = newClock]
       /\ V3' = [V3 EXCEPT ![V9[self].source] = Append(@, msg)]
       /\ V5' = [V5 EXCEPT ![self] = IF V10[self] < 2 THEN "recv" ELSE "done"]
       /\ V4' = self
       /\ V2' = V5'[self]
       /\ V1' = newClock
  /\ UNCHANGED <<V6, V7, V10, V11, V9>>

A9(self) == A3(self) \/ A4(self)

O3 == \A p \in ProcSet : V5[p] = "done"

A7 ==
  /\ O3
  /\ UNCHANGED vars

Next ==
  \/ \E self \in Clients : A8(self)
  \/ \E self \in O4 : A9(self)
  \/ A7

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ \A self \in Clients : WF_vars(A8(self))
  /\ \A self \in O4 : WF_vars(A9(self))

\* Every client and storage eventually finishes.
O5 == <> O3

\* The two storages currently hold the same value.
O1 == V11[Database] = V11[Cache]

\* Eventually the two storages agree forever (this is the property the
\* dual-write race violates: independent FIFO queues let Database and
\* Cache settle on different clients' writes).
O2 == <> [] O1

=============================================================================
