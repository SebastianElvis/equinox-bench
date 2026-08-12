---------------------------- MODULE Solution ----------------------------
(* Two or more clients each write their own identifier to two independent  *)
(* storage services (a database and a cache) over independent FIFO links,  *)
(* modeling the classic dual-write race between a database and a cache.    *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Clients, Database, Cache, Null, Ack

----------------------------------------------------------------------------
(* Hosts and process identifiers *)

O4 == {Database, Cache}
AllHosts == Clients \cup O4
ProcSet == AllHosts

----------------------------------------------------------------------------
(* Vector-clock helpers *)

O7(a, b) == IF a > b THEN a ELSE b

inc(clock, host) == [clock EXCEPT ![host] = clock[host] + 1]

merge(clockA, clockB) == [h \in DOMAIN clockA |-> O7(clockA[h], clockB[h])]

O6(clock, host) == inc(clock, host)
O8(clockA, clockB) == merge(clockA, clockB)

----------------------------------------------------------------------------
(* State *)

VARIABLES V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11
(*
  V1  - trace: identifier of the host that performed the last step
  V2  - trace: control label the acting host reached after the last step
  V3  - per-host FIFO message queues (domain: AllHosts)
  V4  - trace: JSON-style form of the acting host's updated local clock
  V5  - each storage's received-message slot
  V6  - each client's received-message slot
  V7  - each host's local vector clock (domain: AllHosts)
  V8  - each storage's control state
  V9  - each storage's receive count
  V10 - each client's control state
  V11 - each storage's single current stored value
*)

vars == <<V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11>>

----------------------------------------------------------------------------
(* Initial state *)

Init ==
  /\ V1 = Null
  /\ V2 = Null
  /\ V3 = [h \in AllHosts |-> <<>>]
  /\ V4 = [h \in AllHosts |-> 0]
  /\ V5 = [s \in O4 |-> Null]
  /\ V6 = [c \in Clients |-> Null]
  /\ V7 = [h \in AllHosts |-> [h2 \in AllHosts |-> 0]]
  /\ V8 = [s \in O4 |-> "Receive"]
  /\ V9 = [s \in O4 |-> 0]
  /\ V10 = [c \in Clients |-> "Init"]
  /\ V11 = [s \in O4 |-> Null]

----------------------------------------------------------------------------
(* Client actions *)

(* First client step: send the client's own identifier to Database. *)
A6(self) ==
  LET newClock == inc(V7[self], self)
      msg == [dest |-> Database, src |-> self, clock |-> newClock, val |-> self]
  IN /\ V10[self] = "Init"
     /\ V7' = [V7 EXCEPT ![self] = newClock]
     /\ V3' = [V3 EXCEPT ![Database] = Append(V3[Database], msg)]
     /\ V10' = [V10 EXCEPT ![self] = "WaitDB"]
     /\ V1' = self
     /\ V2' = "WaitDB"
     /\ V4' = newClock
     /\ UNCHANGED <<V5, V6, V8, V9, V11>>

SendDatabase(self) == A6(self)

(* Receive the database acknowledgement, then move to the cache write. *)
A2(self) ==
  LET m == Head(V3[self])
      newClock == merge(inc(V7[self], self), m.clock)
  IN /\ V10[self] = "WaitDB"
     /\ V3[self] # <<>>
     /\ m.val = Ack
     /\ m.src = Database
     /\ V7' = [V7 EXCEPT ![self] = newClock]
     /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
     /\ V6' = [V6 EXCEPT ![self] = m]
     /\ V10' = [V10 EXCEPT ![self] = "CacheWrite"]
     /\ V1' = self
     /\ V2' = "CacheWrite"
     /\ V4' = newClock
     /\ UNCHANGED <<V5, V8, V9, V11>>

(* Send the client's own identifier to Cache. *)
A5(self) ==
  LET newClock == inc(V7[self], self)
      msg == [dest |-> Cache, src |-> self, clock |-> newClock, val |-> self]
  IN /\ V10[self] = "CacheWrite"
     /\ V7' = [V7 EXCEPT ![self] = newClock]
     /\ V3' = [V3 EXCEPT ![Cache] = Append(V3[Cache], msg)]
     /\ V10' = [V10 EXCEPT ![self] = "WaitCache"]
     /\ V1' = self
     /\ V2' = "WaitCache"
     /\ V4' = newClock
     /\ UNCHANGED <<V5, V6, V8, V9, V11>>

(* Receive the cache acknowledgement, then finish. *)
A1(self) ==
  LET m == Head(V3[self])
      newClock == merge(inc(V7[self], self), m.clock)
  IN /\ V10[self] = "WaitCache"
     /\ V3[self] # <<>>
     /\ m.val = Ack
     /\ m.src = Cache
     /\ V7' = [V7 EXCEPT ![self] = newClock]
     /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
     /\ V6' = [V6 EXCEPT ![self] = m]
     /\ V10' = [V10 EXCEPT ![self] = "Done"]
     /\ V1' = self
     /\ V2' = "Done"
     /\ V4' = newClock
     /\ UNCHANGED <<V5, V8, V9, V11>>

A8(self) == A6(self) \/ A2(self) \/ A5(self) \/ A1(self)

----------------------------------------------------------------------------
(* Storage actions *)

(* Receive the head message and store its value. *)
A3(self) ==
  LET m == Head(V3[self])
      newClock == merge(inc(V7[self], self), m.clock)
  IN /\ V8[self] = "Receive"
     /\ V3[self] # <<>>
     /\ V7' = [V7 EXCEPT ![self] = newClock]
     /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
     /\ V11' = [V11 EXCEPT ![self] = m.val]
     /\ V9' = [V9 EXCEPT ![self] = V9[self] + 1]
     /\ V5' = [V5 EXCEPT ![self] = m]
     /\ V8' = [V8 EXCEPT ![self] = "Ack"]
     /\ V1' = self
     /\ V2' = "Ack"
     /\ V4' = newClock
     /\ UNCHANGED <<V6, V10>>

(* Acknowledge the last received message, then loop or finish. *)
A4(self) ==
  LET src == V5[self].src
      newClock == inc(V7[self], self)
      msg == [dest |-> src, src |-> self, clock |-> newClock, val |-> Ack]
      nextLabel == IF V9[self] < 2 THEN "Receive" ELSE "Done"
  IN /\ V8[self] = "Ack"
     /\ V7' = [V7 EXCEPT ![self] = newClock]
     /\ V3' = [V3 EXCEPT ![src] = Append(V3[src], msg)]
     /\ V8' = [V8 EXCEPT ![self] = nextLabel]
     /\ V1' = self
     /\ V2' = nextLabel
     /\ V4' = newClock
     /\ UNCHANGED <<V5, V6, V9, V10, V11>>

A9(self) == A3(self) \/ A4(self)

----------------------------------------------------------------------------
(* Completion *)

O3 == /\ \A c \in Clients : V10[c] = "Done"
      /\ \A s \in O4 : V8[s] = "Done"

A7 == /\ O3
      /\ UNCHANGED vars

----------------------------------------------------------------------------
(* Next-state relation and specification *)

Next ==
  \/ \E self \in Clients : A8(self)
  \/ \E self \in O4 : A9(self)
  \/ A7

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ \A self \in Clients : WF_vars(A8(self))
  /\ \A self \in O4 : WF_vars(A9(self))

----------------------------------------------------------------------------
(* Properties *)

O5 == <>O3

O1 == V11[Database] = V11[Cache]

O2 == <>[]O1

=============================================================================
