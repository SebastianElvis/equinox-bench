---------------- MODULE Solution ----------------
EXTENDS Naturals, Sequences, FiniteSets, Json

CONSTANTS Clients, Database, Cache, Null, Ack

VARIABLES V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

\* O4 is the set of storage hosts.
O4 == {Database, Cache}

ProcSet == Clients \cup O4

\* O3 is the initial vector clock for one host.
O3 == [host \in ProcSet |-> 0]

\* O6 increments one component of a vector clock.
O6(clock, host) == [clock EXCEPT ![host] = @ + 1]

inc(clock, host) == O6(clock, host)

\* O7 returns the larger of two clock values.
O7(a, b) == IF a >= b THEN a ELSE b

\* O8 merges two vector clocks component by component.
O8(clockA, clockB) ==
    [host \in ProcSet |-> O7(clockA[host], clockB[host])]

merge(clockA, clockB) == O8(clockA, clockB)

Message(destination, source, clock, value) ==
    [destination |-> destination,
     source      |-> source,
     clock       |-> clock,
     value       |-> value]

ClockJson(clock) == ToJson(clock)

Init ==
    /\ V3 = [host \in ProcSet |-> <<>>]
    /\ V4 = O3
    /\ V2 = Null
    /\ V1 = Null
    /\ V7 = [host \in ProcSet |->
                 IF host \in Clients THEN "A6" ELSE "A3"]
    /\ V10 = [client \in Clients |-> Null]
    /\ V6 = [client \in Clients |-> O3]
    /\ V11 = [storage \in O4 |-> Null]
    /\ V8 = [storage \in O4 |-> 0]
    /\ V9 = [storage \in O4 |-> Null]
    /\ V5 = [storage \in O4 |-> O3]

\* A client sends its database write.
SendDatabase(self) ==
    /\ self \in Clients
    /\ V7[self] = "A6"
    /\ LET newClock == inc(V6[self], self) IN
       /\ V3' = [V3 EXCEPT
                    ![Database] = Append(@,
                        Message(Database, self, newClock, self))]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = V7[self]
       /\ V7' = [V7 EXCEPT ![self] = "A2"]
       /\ V10' = V10
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

A6(self) == SendDatabase(self)

\* A client receives the acknowledgement from the database.
A2(self) ==
    /\ self \in Clients
    /\ V7[self] = "A2"
    /\ Len(V3[self]) > 0
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V6[self], self), message.clock)
       IN
       /\ message.destination = self
       /\ message.source = Database
       /\ message.value = Ack
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = V7[self]
       /\ V7' = [V7 EXCEPT ![self] = "A5"]
       /\ V10' = [V10 EXCEPT ![self] = message]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

\* A client sends its cache write after its database acknowledgement.
A5(self) ==
    /\ self \in Clients
    /\ V7[self] = "A5"
    /\ LET newClock == inc(V6[self], self) IN
       /\ V3' = [V3 EXCEPT
                    ![Cache] = Append(@,
                        Message(Cache, self, newClock, self))]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = V7[self]
       /\ V7' = [V7 EXCEPT ![self] = "A1"]
       /\ V10' = V10
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

\* A client receives the acknowledgement from the cache.
A1(self) ==
    /\ self \in Clients
    /\ V7[self] = "A1"
    /\ Len(V3[self]) > 0
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V6[self], self), message.clock)
       IN
       /\ message.destination = self
       /\ message.source = Cache
       /\ message.value = Ack
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = V7[self]
       /\ V7' = [V7 EXCEPT ![self] = "Done"]
       /\ V10' = [V10 EXCEPT ![self] = message]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

A8(self) ==
    \/ A6(self)
    \/ A2(self)
    \/ A5(self)
    \/ A1(self)

\* A storage host receives one client write.
A3(self) ==
    /\ self \in O4
    /\ V7[self] = "A3"
    /\ Len(V3[self]) > 0
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V5[self], self), message.clock)
       IN
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = V7[self]
       /\ V7' = [V7 EXCEPT ![self] = "A4"]
       /\ V11' = [V11 EXCEPT ![self] = message.value]
       /\ V8' = [V8 EXCEPT ![self] = @ + 1]
       /\ V9' = [V9 EXCEPT ![self] = message]
       /\ V5' = [V5 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V10, V6>>

\* A storage host sends an acknowledgement for its last received write.
A4(self) ==
    /\ self \in O4
    /\ V7[self] = "A4"
    /\ V9[self] # Null
    /\ LET message == V9[self]
           newClock == inc(V5[self], self)
       IN
       /\ V3' = [V3 EXCEPT
                    ![message.source] = Append(@,
                        Message(message.source, self, newClock, Ack))]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = V7[self]
       /\ V7' = [V7 EXCEPT ![self] =
                    IF V8[self] < Cardinality(Clients)
                    THEN "A3"
                    ELSE "Done"]
       /\ V10' = V10
       /\ V6' = V6
       /\ UNCHANGED <<V11, V8, V9>>
       /\ V5' = [V5 EXCEPT ![self] = newClock]

A9(self) ==
    \/ A3(self)
    \/ A4(self)

A7 ==
    /\ \A self \in ProcSet : V7[self] = "Done"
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

O5 == \A self \in ProcSet : <>(V7[self] = "Done")

O1 == \A left \in O4 : \A right \in O4 : V11[left] = V11[right]

O2 == <>([]O1)

=================================================
