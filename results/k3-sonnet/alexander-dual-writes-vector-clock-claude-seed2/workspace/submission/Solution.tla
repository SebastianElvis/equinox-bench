---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Clients, Database, Cache, Null, Ack

VARIABLES V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5

O4 == {Database, Cache}
ProcSet == Clients \cup O4

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

O7(a, b) == IF a >= b THEN a ELSE b

inc(clock, host) == [clock EXCEPT ![host] = clock[host] + 1]

merge(clockA, clockB) == [h \in DOMAIN clockA |-> O7(clockA[h], clockB[h])]

ZeroClock == [p \in ProcSet |-> 0]

Digits == <<"0", "1", "2", "3", "4", "5", "6", "7", "8", "9">>
RECURSIVE NatToString(_)
NatToString(n) == IF n < 10 THEN Digits[n + 1]
                   ELSE NatToString(n \div 10) \o Digits[(n % 10) + 1]

RECURSIVE JsonEntries(_, _, _)
JsonEntries(clock, S, idx) ==
  IF S = {} THEN ""
  ELSE LET p == CHOOSE q \in S : TRUE
       IN "\"" \o NatToString(idx) \o "\":" \o NatToString(clock[p])
          \o (IF S \ {p} = {} THEN "" ELSE "," \o JsonEntries(clock, S \ {p}, idx + 1))

ToJsonClock(clock) == "{" \o JsonEntries(clock, DOMAIN clock, 0) \o "}"

O3 == ProcSet
O6(clock, host) == inc(clock, host)
O8(clockA, clockB) == merge(clockA, clockB)

Init ==
  /\ V3 = [p \in ProcSet |-> <<>>]
  /\ V4 = ZeroClock
  /\ V2 = Null
  /\ V1 = Null
  /\ V7 = [p \in ProcSet |-> IF p \in Clients THEN "SendDatabase" ELSE "Receive"]
  /\ V10 = [s \in O4 |-> 0]
  /\ V6 = [s \in O4 |-> ZeroClock]
  /\ V11 = [s \in O4 |-> Null]
  /\ V8 = [s \in O4 |-> Null]
  /\ V9 = [c \in Clients |-> Null]
  /\ V5 = [c \in Clients |-> ZeroClock]

SendDatabase(self) ==
  /\ V7[self] = "SendDatabase"
  /\ LET newClock == inc(V5[self], self)
         msg == [dest |-> Database, source |-> self, clock |-> newClock, value |-> self]
     IN /\ V5' = [V5 EXCEPT ![self] = newClock]
        /\ V3' = [V3 EXCEPT ![Database] = Append(@, msg)]
        /\ V7' = [V7 EXCEPT ![self] = "WaitDatabaseAck"]
        /\ V2' = self
        /\ V1' = "WaitDatabaseAck"
        /\ V4' = ToJsonClock(newClock)
        /\ UNCHANGED <<V6, V11, V8, V9, V10>>

A6(self) == SendDatabase(self)

A2(self) ==
  /\ V7[self] = "WaitDatabaseAck"
  /\ V3[self] # <<>>
  /\ LET msg == Head(V3[self])
         newClock == merge(inc(V5[self], self), msg.clock)
     IN /\ msg.source = Database
        /\ msg.value = Ack
        /\ V9' = [V9 EXCEPT ![self] = msg]
        /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
        /\ V5' = [V5 EXCEPT ![self] = newClock]
        /\ V7' = [V7 EXCEPT ![self] = "SendCache"]
        /\ V2' = self
        /\ V1' = "SendCache"
        /\ V4' = ToJsonClock(newClock)
        /\ UNCHANGED <<V6, V11, V8, V10>>

A5(self) ==
  /\ V7[self] = "SendCache"
  /\ LET newClock == inc(V5[self], self)
         msg == [dest |-> Cache, source |-> self, clock |-> newClock, value |-> self]
     IN /\ V5' = [V5 EXCEPT ![self] = newClock]
        /\ V3' = [V3 EXCEPT ![Cache] = Append(@, msg)]
        /\ V7' = [V7 EXCEPT ![self] = "WaitCacheAck"]
        /\ V2' = self
        /\ V1' = "WaitCacheAck"
        /\ V4' = ToJsonClock(newClock)
        /\ UNCHANGED <<V6, V11, V8, V9, V10>>

A1(self) ==
  /\ V7[self] = "WaitCacheAck"
  /\ V3[self] # <<>>
  /\ LET msg == Head(V3[self])
         newClock == merge(inc(V5[self], self), msg.clock)
     IN /\ msg.source = Cache
        /\ msg.value = Ack
        /\ V9' = [V9 EXCEPT ![self] = msg]
        /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
        /\ V5' = [V5 EXCEPT ![self] = newClock]
        /\ V7' = [V7 EXCEPT ![self] = "Done"]
        /\ V2' = self
        /\ V1' = "Done"
        /\ V4' = ToJsonClock(newClock)
        /\ UNCHANGED <<V6, V11, V8, V10>>

A8(self) == A6(self) \/ A2(self) \/ A5(self) \/ A1(self)

A3(self) ==
  /\ V7[self] = "Receive"
  /\ V3[self] # <<>>
  /\ LET msg == Head(V3[self])
         newClock == merge(inc(V6[self], self), msg.clock)
     IN /\ V8' = [V8 EXCEPT ![self] = msg]
        /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
        /\ V11' = [V11 EXCEPT ![self] = msg.value]
        /\ V10' = [V10 EXCEPT ![self] = @ + 1]
        /\ V6' = [V6 EXCEPT ![self] = newClock]
        /\ V7' = [V7 EXCEPT ![self] = "SendAck"]
        /\ V2' = self
        /\ V1' = "SendAck"
        /\ V4' = ToJsonClock(newClock)
        /\ UNCHANGED <<V5, V9>>

A4(self) ==
  /\ V7[self] = "SendAck"
  /\ LET newClock == inc(V6[self], self)
         msg == [dest |-> V8[self].source, source |-> self, clock |-> newClock, value |-> Ack]
         nextLabel == IF V10[self] < Cardinality(Clients) THEN "Receive" ELSE "Done"
     IN /\ V6' = [V6 EXCEPT ![self] = newClock]
        /\ V3' = [V3 EXCEPT ![V8[self].source] = Append(@, msg)]
        /\ V7' = [V7 EXCEPT ![self] = nextLabel]
        /\ V2' = self
        /\ V1' = nextLabel
        /\ V4' = ToJsonClock(newClock)
        /\ UNCHANGED <<V11, V8, V10, V5, V9>>

A9(self) == A3(self) \/ A4(self)

A7 ==
  /\ \A p \in ProcSet : V7[p] = "Done"
  /\ UNCHANGED vars

Next ==
  \/ \E c \in Clients : A8(c)
  \/ \E s \in O4 : A9(s)
  \/ A7

Spec == Init /\ [][Next]_vars
        /\ \A c \in Clients : WF_vars(A8(c))
        /\ \A s \in O4 : WF_vars(A9(s))

O5 == <>(\A p \in ProcSet : V7[p] = "Done")

O1 == \A s1, s2 \in O4 : V11[s1] = V11[s2]

O2 == <>[]O1

===========================================================================
