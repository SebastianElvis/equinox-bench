----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Clients, Database, Cache, Null, Ack

O4 == {Database, Cache}

ProcSet == Clients \cup O4

ASSUME /\ IsFiniteSet(Clients)
       /\ Cardinality(Clients) >= 2
       /\ Database # Cache
       /\ Database \notin Clients
       /\ Cache \notin Clients
       /\ Null # Ack
       /\ Null \notin ProcSet
       /\ Ack \notin ProcSet

O3 == [host \in ProcSet |-> 0]

inc(clock, host) == [clock EXCEPT ![host] = @ + 1]

O6(clock, host) == inc(clock, host)

O7(a, b) == IF a >= b THEN a ELSE b

merge(clockA, clockB) ==
    [host \in ProcSet |-> O7(clockA[host], clockB[host])]

O8(clockA, clockB) == merge(clockA, clockB)

VARIABLES V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

ClockJson(clock) == [host \in ProcSet |-> clock[host]]

Message(destination, source, clock, value) ==
    [destination |-> destination,
     source      |-> source,
     clock       |-> clock,
     value       |-> value]

AllDone == \A self \in ProcSet : V5[self] = "Done"

Init ==
    /\ V3 = [host \in ProcSet |-> <<>>]
    /\ V4 = O3
    /\ V2 = Null
    /\ V1 = Null
    /\ V7 = [self \in Clients |-> Null]
    /\ V10 = [self \in Clients |-> O3]
    /\ V6 = [self \in O4 |-> Null]
    /\ V11 = [self \in O4 |-> Null]
    /\ V8 = [self \in O4 |-> 0]
    /\ V9 = [self \in O4 |-> O3]
    /\ V5 = [self \in ProcSet |->
                 IF self \in Clients THEN "A6" ELSE "A3"]

SendDatabase(self) ==
    /\ self \in Clients
    /\ V5[self] = "A6"
    /\ LET nextClock == inc(V10[self], self)
           message == Message(Database, self, nextClock, self)
       IN /\ V3' = [V3 EXCEPT ![Database] = Append(@, message)]
          /\ V4' = ClockJson(nextClock)
          /\ V2' = self
          /\ V1' = V5[self]
          /\ V10' = [V10 EXCEPT ![self] = nextClock]
    /\ V5' = [V5 EXCEPT ![self] = "A2"]
    /\ UNCHANGED <<V7, V6, V11, V8, V9>>

A6(self) == SendDatabase(self)

A2(self) ==
    /\ self \in Clients
    /\ V5[self] = "A2"
    /\ Len(V3[self]) > 0
    /\ LET message == Head(V3[self])
           nextClock == merge(inc(V10[self], self), message.clock)
       IN /\ message.destination = self
          /\ message.source = Database
          /\ message.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = ClockJson(nextClock)
          /\ V2' = self
          /\ V1' = V5[self]
          /\ V7' = [V7 EXCEPT ![self] = message]
          /\ V10' = [V10 EXCEPT ![self] = nextClock]
    /\ V5' = [V5 EXCEPT ![self] = "A5"]
    /\ UNCHANGED <<V6, V11, V8, V9>>

A5(self) ==
    /\ self \in Clients
    /\ V5[self] = "A5"
    /\ LET nextClock == inc(V10[self], self)
           message == Message(Cache, self, nextClock, self)
       IN /\ V3' = [V3 EXCEPT ![Cache] = Append(@, message)]
          /\ V4' = ClockJson(nextClock)
          /\ V2' = self
          /\ V1' = V5[self]
          /\ V10' = [V10 EXCEPT ![self] = nextClock]
    /\ V5' = [V5 EXCEPT ![self] = "A1"]
    /\ UNCHANGED <<V7, V6, V11, V8, V9>>

A1(self) ==
    /\ self \in Clients
    /\ V5[self] = "A1"
    /\ Len(V3[self]) > 0
    /\ LET message == Head(V3[self])
           nextClock == merge(inc(V10[self], self), message.clock)
       IN /\ message.destination = self
          /\ message.source = Cache
          /\ message.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = ClockJson(nextClock)
          /\ V2' = self
          /\ V1' = V5[self]
          /\ V7' = [V7 EXCEPT ![self] = message]
          /\ V10' = [V10 EXCEPT ![self] = nextClock]
    /\ V5' = [V5 EXCEPT ![self] = "Done"]
    /\ UNCHANGED <<V6, V11, V8, V9>>

A8(self) ==
    \/ A6(self)
    \/ A2(self)
    \/ A5(self)
    \/ A1(self)

A3(self) ==
    /\ self \in O4
    /\ V5[self] = "A3"
    /\ Len(V3[self]) > 0
    /\ LET message == Head(V3[self])
           nextClock == merge(inc(V9[self], self), message.clock)
       IN /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = ClockJson(nextClock)
          /\ V2' = self
          /\ V1' = V5[self]
          /\ V6' = [V6 EXCEPT ![self] = message]
          /\ V11' = [V11 EXCEPT ![self] = message.value]
          /\ V8' = [V8 EXCEPT ![self] = @ + 1]
          /\ V9' = [V9 EXCEPT ![self] = nextClock]
    /\ V5' = [V5 EXCEPT ![self] = "A4"]
    /\ UNCHANGED <<V7, V10>>

A4(self) ==
    /\ self \in O4
    /\ V5[self] = "A4"
    /\ LET destination == V6[self].source
           nextClock == inc(V9[self], self)
           message == Message(destination, self, nextClock, Ack)
       IN /\ V3' = [V3 EXCEPT ![destination] = Append(@, message)]
          /\ V4' = ClockJson(nextClock)
          /\ V2' = self
          /\ V1' = V5[self]
          /\ V9' = [V9 EXCEPT ![self] = nextClock]
    /\ V5' = [V5 EXCEPT ![self] =
                  IF V8[self] < 2 THEN "A3" ELSE "Done"]
    /\ UNCHANGED <<V7, V10, V6, V11, V8>>

A9(self) ==
    \/ A3(self)
    \/ A4(self)

A7 ==
    /\ AllDone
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

O5 == <>AllDone

O1 == \A left \in O4 : \A right \in O4 : V11[left] = V11[right]

O2 == <>[]O1

=============================================================================
