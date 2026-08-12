------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Clients, Database, Cache, Null, Ack

VARIABLES V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5

O4 == {Database, Cache}

ProcSet == Clients \cup O4

O3 == [host \in ProcSet |-> 0]

O7(a, b) == IF a >= b THEN a ELSE b

O6(clock, host) == [clock EXCEPT ![host] = @ + 1]

O8(clockA, clockB) ==
    [host \in ProcSet |-> O7(clockA[host], clockB[host])]

inc(clock, host) == O6(clock, host)

merge(clockA, clockB) == O8(clockA, clockB)

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

Message(destination, source, clock, value) ==
    [destination |-> destination,
     source      |-> source,
     clock       |-> clock,
     value       |-> value]

ClockType == [ProcSet -> Nat]

MessageType ==
    [destination : ProcSet,
     source      : ProcSet,
     clock       : ClockType,
     value       : Clients \cup {Ack}]

TypeOK ==
    /\ V3 \in [ProcSet -> Seq(MessageType)]
    /\ V4 \in ClockType
    /\ V2 \in ProcSet \cup {Null}
    /\ V1 \in {"A6", "A2", "A5", "A1", "A3", "A4", "Done", Null}
    /\ V7 \in [ProcSet -> {"A6", "A2", "A5", "A1", "A3", "A4", "Done"}]
    /\ V10 \in [Clients -> MessageType \cup {Null}]
    /\ V6 \in [Clients -> ClockType]
    /\ V11 \in [O4 -> Clients \cup {Null}]
    /\ V8 \in [O4 -> Nat]
    /\ V9 \in [O4 -> MessageType \cup {Null}]
    /\ V5 \in [O4 -> ClockType]

Init ==
    /\ V3 = [host \in ProcSet |-> <<>>]
    /\ V4 = O3
    /\ V2 = Null
    /\ V1 = Null
    /\ V7 = [self \in ProcSet |-> IF self \in Clients THEN "A6" ELSE "A3"]
    /\ V10 = [self \in Clients |-> Null]
    /\ V6 = [self \in Clients |-> O3]
    /\ V11 = [self \in O4 |-> Null]
    /\ V8 = [self \in O4 |-> 0]
    /\ V9 = [self \in O4 |-> Null]
    /\ V5 = [self \in O4 |-> O3]

A6(self) ==
    /\ V7[self] = "A6"
    /\ LET newClock == inc(V6[self], self)
       IN /\ V3' = [V3 EXCEPT
                         ![Database] = Append(@,
                             Message(Database, self, newClock, self))]
          /\ V4' = newClock
          /\ V2' = self
          /\ V1' = V7[self]
          /\ V7' = [V7 EXCEPT ![self] = "A2"]
          /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ UNCHANGED <<V10, V11, V8, V9, V5>>

SendDatabase(self) == A6(self)

A2(self) ==
    /\ V7[self] = "A2"
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V6[self], self), message.clock)
       IN /\ message.destination = self
          /\ message.source = Database
          /\ message.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = newClock
          /\ V2' = self
          /\ V1' = V7[self]
          /\ V7' = [V7 EXCEPT ![self] = "A5"]
          /\ V10' = [V10 EXCEPT ![self] = message]
          /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ UNCHANGED <<V11, V8, V9, V5>>

A5(self) ==
    /\ V7[self] = "A5"
    /\ LET newClock == inc(V6[self], self)
       IN /\ V3' = [V3 EXCEPT
                         ![Cache] = Append(@,
                             Message(Cache, self, newClock, self))]
          /\ V4' = newClock
          /\ V2' = self
          /\ V1' = V7[self]
          /\ V7' = [V7 EXCEPT ![self] = "A1"]
          /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ UNCHANGED <<V10, V11, V8, V9, V5>>

A1(self) ==
    /\ V7[self] = "A1"
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V6[self], self), message.clock)
       IN /\ message.destination = self
          /\ message.source = Cache
          /\ message.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = newClock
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

A3(self) ==
    /\ V7[self] = "A3"
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V5[self], self), message.clock)
       IN /\ message.destination = self
          /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = newClock
          /\ V2' = self
          /\ V1' = V7[self]
          /\ V7' = [V7 EXCEPT ![self] = "A4"]
          /\ V11' = [V11 EXCEPT ![self] = message.value]
          /\ V8' = [V8 EXCEPT ![self] = @ + 1]
          /\ V9' = [V9 EXCEPT ![self] = message]
          /\ V5' = [V5 EXCEPT ![self] = newClock]
    /\ UNCHANGED <<V10, V6>>

A4(self) ==
    /\ V7[self] = "A4"
    /\ LET destination == V9[self].source
           newClock == inc(V5[self], self)
       IN /\ V3' = [V3 EXCEPT
                         ![destination] = Append(@,
                             Message(destination, self, newClock, Ack))]
          /\ V4' = newClock
          /\ V2' = self
          /\ V1' = V7[self]
          /\ V7' = [V7 EXCEPT
                         ![self] = IF V8[self] < Cardinality(Clients)
                                   THEN "A3"
                                   ELSE "Done"]
          /\ V5' = [V5 EXCEPT ![self] = newClock]
    /\ UNCHANGED <<V10, V6, V11, V8, V9>>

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

O5 == <> (\A self \in ProcSet : V7[self] = "Done")

O1 == \A left \in O4, right \in O4 : V11[left] = V11[right]

O2 == <>[]O1

=============================================================================
