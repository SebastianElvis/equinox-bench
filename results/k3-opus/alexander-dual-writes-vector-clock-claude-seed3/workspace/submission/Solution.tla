--------------------------------- MODULE Solution ---------------------------------
(***************************************************************************)
(* The dual-write problem: every client writes its own value first to the  *)
(* database and, only after the database acknowledgement, to the cache.    *)
(* Both storages are independent FIFO destinations, so concurrent clients  *)
(* may be observed in different orders by the two storages and the final   *)
(* stored values may disagree.  Vector clocks are carried on every message *)
(* and the last event (host, control label, clock) is exported as trace    *)
(* visualization state.                                                    *)
(***************************************************************************)
EXTENDS Naturals, Sequences, Json

CONSTANTS Clients, Database, Cache, Null, Ack

(* The storages of the system. *)
O4 == {Database, Cache}

(* Every host that owns a vector-clock component and a message queue. *)
Hosts == Clients \cup O4

(* Max *)
O7(a, b) == IF a > b THEN a ELSE b

(* merge: pointwise maximum of two vector clocks. *)
O8(clockA, clockB) == [h \in DOMAIN clockA |-> O7(clockA[h], clockB[h])]
merge(clockA, clockB) == O8(clockA, clockB)

(* inc: increment the component of one host in a vector clock. *)
O6(clock, host) == [clock EXCEPT ![host] = @ + 1]
inc(clock, host) == O6(clock, host)

(* The all-zero vector clock. *)
ZeroClock == [h \in Hosts |-> 0]

VARIABLES V3,   \* message queues, one FIFO sequence per host
          V4,   \* trace: clock of the last acting host, as JSON
          V2,   \* trace: last acting host
          V1,   \* trace: control label of the last event
          V7,   \* per client: last received message
          V10,  \* per client: local vector clock
          V6,   \* per storage: last received message
          V11,  \* per storage: current stored value
          V8,   \* per storage: number of received writes
          V9,   \* per storage: local vector clock
          V5    \* control state of every process

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

ProcSet == (Clients) \cup (O4)

O3 == ProcSet

Init == /\ V3 = [h \in Hosts |-> << >>]
        /\ V4 = ZeroClock
        /\ V2 = Null
        /\ V1 = Null
        /\ V7 = [c \in Clients |-> Null]
        /\ V10 = [c \in Clients |-> ZeroClock]
        /\ V6 = [s \in O4 |-> Null]
        /\ V11 = [s \in O4 |-> Null]
        /\ V8 = [s \in O4 |-> 0]
        /\ V9 = [s \in O4 |-> ZeroClock]
        /\ V5 = [self \in ProcSet |-> IF self \in Clients THEN "SendDatabase"
                                                          ELSE "ReceiveWrite"]

(***************************************************************************)
(* Client actions.                                                         *)
(***************************************************************************)

SendDatabase(self) ==
  /\ V5[self] = "SendDatabase"
  /\ LET newClock == inc(V10[self], self)
         msg == [dest |-> Database, source |-> self,
                 clock |-> newClock, value |-> self]
     IN /\ V10' = [V10 EXCEPT ![self] = newClock]
        /\ V3' = [V3 EXCEPT ![Database] = Append(V3[Database], msg)]
        /\ V4' = ToJson(newClock)
  /\ V2' = self
  /\ V1' = "SendDatabase"
  /\ V5' = [V5 EXCEPT ![self] = "ReceiveDatabaseAck"]
  /\ UNCHANGED <<V7, V6, V11, V8, V9>>

A6(self) == SendDatabase(self)

A2(self) ==
  /\ V5[self] = "ReceiveDatabaseAck"
  /\ V3[self] # << >>
  /\ LET m == Head(V3[self])
         newClock == merge(inc(V10[self], self), m.clock)
     IN /\ m.value = Ack
        /\ m.source = Database
        /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
        /\ V7' = [V7 EXCEPT ![self] = m]
        /\ V10' = [V10 EXCEPT ![self] = newClock]
        /\ V4' = ToJson(newClock)
  /\ V2' = self
  /\ V1' = "ReceiveDatabaseAck"
  /\ V5' = [V5 EXCEPT ![self] = "SendCache"]
  /\ UNCHANGED <<V6, V11, V8, V9>>

A5(self) ==
  /\ V5[self] = "SendCache"
  /\ LET newClock == inc(V10[self], self)
         msg == [dest |-> Cache, source |-> self,
                 clock |-> newClock, value |-> self]
     IN /\ V10' = [V10 EXCEPT ![self] = newClock]
        /\ V3' = [V3 EXCEPT ![Cache] = Append(V3[Cache], msg)]
        /\ V4' = ToJson(newClock)
  /\ V2' = self
  /\ V1' = "SendCache"
  /\ V5' = [V5 EXCEPT ![self] = "ReceiveCacheAck"]
  /\ UNCHANGED <<V7, V6, V11, V8, V9>>

A1(self) ==
  /\ V5[self] = "ReceiveCacheAck"
  /\ V3[self] # << >>
  /\ LET m == Head(V3[self])
         newClock == merge(inc(V10[self], self), m.clock)
     IN /\ m.value = Ack
        /\ m.source = Cache
        /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
        /\ V7' = [V7 EXCEPT ![self] = m]
        /\ V10' = [V10 EXCEPT ![self] = newClock]
        /\ V4' = ToJson(newClock)
  /\ V2' = self
  /\ V1' = "ReceiveCacheAck"
  /\ V5' = [V5 EXCEPT ![self] = "Done"]
  /\ UNCHANGED <<V6, V11, V8, V9>>

A8(self) == SendDatabase(self) \/ A2(self) \/ A5(self) \/ A1(self)

(***************************************************************************)
(* Storage actions.                                                        *)
(***************************************************************************)

A3(self) ==
  /\ V5[self] = "ReceiveWrite"
  /\ V3[self] # << >>
  /\ LET m == Head(V3[self])
         newClock == merge(inc(V9[self], self), m.clock)
     IN /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
        /\ V6' = [V6 EXCEPT ![self] = m]
        /\ V11' = [V11 EXCEPT ![self] = m.value]
        /\ V9' = [V9 EXCEPT ![self] = newClock]
        /\ V4' = ToJson(newClock)
  /\ V8' = [V8 EXCEPT ![self] = V8[self] + 1]
  /\ V2' = self
  /\ V1' = "ReceiveWrite"
  /\ V5' = [V5 EXCEPT ![self] = "SendAck"]
  /\ UNCHANGED <<V7, V10>>

A4(self) ==
  /\ V5[self] = "SendAck"
  /\ LET dst == V6[self].source
         newClock == inc(V9[self], self)
         msg == [dest |-> dst, source |-> self,
                 clock |-> newClock, value |-> Ack]
     IN /\ V9' = [V9 EXCEPT ![self] = newClock]
        /\ V3' = [V3 EXCEPT ![dst] = Append(V3[dst], msg)]
        /\ V4' = ToJson(newClock)
  /\ V2' = self
  /\ V1' = "SendAck"
  /\ V5' = [V5 EXCEPT ![self] = IF V8[self] < 2 THEN "ReceiveWrite" ELSE "Done"]
  /\ UNCHANGED <<V7, V10, V6, V11, V8>>

A9(self) == A3(self) \/ A4(self)

(***************************************************************************)
(* Allow infinite stuttering once every process is done.                   *)
(***************************************************************************)
A7 == /\ \A self \in ProcSet: V5[self] = "Done"
      /\ UNCHANGED vars

Next == \/ (\E self \in Clients: A8(self))
        \/ (\E self \in O4: A9(self))
        \/ A7

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Clients : WF_vars(A8(self))
        /\ \A self \in O4 : WF_vars(A9(self))

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

(* Termination *)
O5 == <>(\A self \in ProcSet: V5[self] = "Done")

(* Consistency: all storages currently hold the same value. *)
O1 == \A s1, s2 \in O4 : V11[s1] = V11[s2]

(* Eventual consistency: the dual write race violates this. *)
O2 == <>[]O1

====================================================================================
