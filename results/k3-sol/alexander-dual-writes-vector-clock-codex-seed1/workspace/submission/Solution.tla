------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

CONSTANTS Clients, Database, Cache, Null, Ack

VARIABLES V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

O4 == {Database, Cache}

O3 == Clients \cup O4

ProcSet == O3

ZeroClock == [host \in ProcSet |-> 0]

O7(a, b) == IF a >= b THEN a ELSE b

O6(clock, host) == [clock EXCEPT ![host] = @ + 1]

inc(clock, host) == O6(clock, host)

O8(clockA, clockB) ==
    [host \in ProcSet |-> O7(clockA[host], clockB[host])]

merge(clockA, clockB) == O8(clockA, clockB)

Init ==
    /\ V3 = [host \in ProcSet |-> <<>>]
    /\ V4 = ZeroClock
    /\ V2 = Null
    /\ V1 = Null
    /\ V7 = [host \in ProcSet |->
                 IF host \in Clients THEN "A6" ELSE "A3"]
    /\ V10 = [client \in Clients |-> Null]
    /\ V6 = [client \in Clients |-> ZeroClock]
    /\ V11 = [storage \in O4 |-> Null]
    /\ V8 = [storage \in O4 |-> 0]
    /\ V9 = [storage \in O4 |-> Null]
    /\ V5 = [storage \in O4 |-> ZeroClock]

SendDatabase(self) ==
    /\ self \in Clients
    /\ V7[self] = "A6"
    /\ LET newClock == inc(V6[self], self)
           message == [destination |-> Database,
                       source      |-> self,
                       clock       |-> newClock,
                       value       |-> self]
       IN /\ V3' = [V3 EXCEPT ![Database] = Append(@, message)]
          /\ V4' = newClock
          /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ V2' = self
    /\ V1' = V7[self]
    /\ V7' = [V7 EXCEPT ![self] = "A2"]
    /\ UNCHANGED <<V10, V11, V8, V9, V5>>

A6(self) == SendDatabase(self)

A2(self) ==
    /\ self \in Clients
    /\ V7[self] = "A2"
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V6[self], self), message.clock)
       IN /\ message.destination = self
          /\ message.source = Database
          /\ message.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = newClock
          /\ V10' = [V10 EXCEPT ![self] = message]
          /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ V2' = self
    /\ V1' = V7[self]
    /\ V7' = [V7 EXCEPT ![self] = "A5"]
    /\ UNCHANGED <<V11, V8, V9, V5>>

A5(self) ==
    /\ self \in Clients
    /\ V7[self] = "A5"
    /\ LET newClock == inc(V6[self], self)
           message == [destination |-> Cache,
                       source      |-> self,
                       clock       |-> newClock,
                       value       |-> self]
       IN /\ V3' = [V3 EXCEPT ![Cache] = Append(@, message)]
          /\ V4' = newClock
          /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ V2' = self
    /\ V1' = V7[self]
    /\ V7' = [V7 EXCEPT ![self] = "A1"]
    /\ UNCHANGED <<V10, V11, V8, V9, V5>>

A1(self) ==
    /\ self \in Clients
    /\ V7[self] = "A1"
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V6[self], self), message.clock)
       IN /\ message.destination = self
          /\ message.source = Cache
          /\ message.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = newClock
          /\ V10' = [V10 EXCEPT ![self] = message]
          /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ V2' = self
    /\ V1' = V7[self]
    /\ V7' = [V7 EXCEPT ![self] = "Done"]
    /\ UNCHANGED <<V11, V8, V9, V5>>

A8(self) ==
    \/ A6(self)
    \/ A2(self)
    \/ A5(self)
    \/ A1(self)

A3(self) ==
    /\ self \in O4
    /\ V7[self] = "A3"
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V5[self], self), message.clock)
       IN /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
          /\ V4' = newClock
          /\ V11' = [V11 EXCEPT ![self] = message.value]
          /\ V8' = [V8 EXCEPT ![self] = @ + 1]
          /\ V9' = [V9 EXCEPT ![self] = message]
          /\ V5' = [V5 EXCEPT ![self] = newClock]
    /\ V2' = self
    /\ V1' = V7[self]
    /\ V7' = [V7 EXCEPT ![self] = "A4"]
    /\ UNCHANGED <<V10, V6>>

A4(self) ==
    /\ self \in O4
    /\ V7[self] = "A4"
    /\ LET newClock == inc(V5[self], self)
           destination == V9[self].source
           message == [destination |-> destination,
                       source      |-> self,
                       clock       |-> newClock,
                       value       |-> Ack]
       IN /\ V3' = [V3 EXCEPT ![destination] = Append(@, message)]
          /\ V4' = newClock
          /\ V5' = [V5 EXCEPT ![self] = newClock]
    /\ V2' = self
    /\ V1' = V7[self]
    /\ V7' = [V7 EXCEPT ![self] =
                  IF V8[self] < 2 THEN "A3" ELSE "Done"]
    /\ UNCHANGED <<V10, V6, V11, V8, V9>>

A9(self) ==
    \/ A3(self)
    \/ A4(self)

AllDone == \A self \in ProcSet : V7[self] = "Done"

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
    /\ (\A self \in Clients : WF_vars(A8(self)))
    /\ (\A self \in O4 : WF_vars(A9(self)))

O5 == <>AllDone

O1 == \A left \in O4 : \A right \in O4 : V11[left] = V11[right]

O2 == <>[]O1

=============================================================================
