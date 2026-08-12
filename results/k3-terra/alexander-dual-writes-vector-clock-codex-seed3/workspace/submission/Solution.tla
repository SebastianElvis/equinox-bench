---------------- MODULE Solution ----------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Clients, Database, Cache, Null, Ack

ASSUME /\ IsFiniteSet(Clients)
       /\ Cardinality(Clients) >= 2
       /\ Database # Cache
       /\ Database \notin Clients
       /\ Cache \notin Clients
       /\ Null \notin (Clients \cup {Database, Cache})
       /\ Ack \notin (Clients \cup {Database, Cache, Null})

O4 == {Database, Cache}

ProcSet == Clients \cup O4

O3 == [host \in ProcSet |-> 0]

O7(a, b) == IF a >= b THEN a ELSE b

inc(clock, host) == [clock EXCEPT ![host] = @ + 1]

O6(clock, host) == inc(clock, host)

merge(clockA, clockB) ==
    [host \in ProcSet |-> O7(clockA[host], clockB[host])]

O8(clockA, clockB) == merge(clockA, clockB)

ClockJson(clock) == [host \in ProcSet |-> clock[host]]

Message(destination, source, clock, value) ==
    [destination |-> destination,
     source      |-> source,
     clock       |-> clock,
     value       |-> value]

ClockType == [ProcSet -> Nat]

WriteMessageType ==
    [destination : O4, source : Clients, clock : ClockType, value : Clients]

AcknowledgementMessageType ==
    [destination : Clients, source : O4, clock : ClockType, value : {Ack}]

MessageType == WriteMessageType \cup AcknowledgementMessageType

ClientStart == "A6"
ClientWaitDatabase == "A2"
ClientSendCache == "A5"
ClientWaitCache == "A1"
StorageReceive == "A3"
StorageAcknowledge == "A4"
Done == "Done"

VARIABLES V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

Init ==
    /\ V3 = [host \in ProcSet |-> <<>>]
    /\ V4 = O3
    /\ V2 = Null
    /\ V1 = Null
    /\ V7 = [host \in ProcSet |->
                IF host \in Clients THEN ClientStart ELSE StorageReceive]
    /\ V10 = [client \in Clients |-> Null]
    /\ V6 = [client \in Clients |-> O3]
    /\ V11 = [storage \in O4 |-> Null]
    /\ V8 = [storage \in O4 |-> 0]
    /\ V9 = [storage \in O4 |-> Null]
    /\ V5 = [storage \in O4 |-> O3]

SendDatabase(self) ==
    LET newClock == inc(V6[self], self) IN
    /\ self \in Clients
    /\ V7[self] = ClientStart
    /\ V3' = [V3 EXCEPT
                 ![Database] = Append(@,
                     Message(Database, self, newClock, self))]
    /\ V4' = ClockJson(newClock)
    /\ V2' = self
    /\ V1' = ClientStart
    /\ V7' = [V7 EXCEPT ![self] = ClientWaitDatabase]
    /\ V10' = V10
    /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ UNCHANGED <<V11, V8, V9, V5>>

A6(self) == SendDatabase(self)

A2(self) ==
    /\ self \in Clients
    /\ V7[self] = ClientWaitDatabase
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
       /\ V1' = ClientWaitDatabase
       /\ V7' = [V7 EXCEPT ![self] = ClientSendCache]
       /\ V10' = [V10 EXCEPT ![self] = message]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

A5(self) ==
    LET newClock == inc(V6[self], self) IN
    /\ self \in Clients
    /\ V7[self] = ClientSendCache
    /\ V3' = [V3 EXCEPT
                 ![Cache] = Append(@,
                     Message(Cache, self, newClock, self))]
    /\ V4' = ClockJson(newClock)
    /\ V2' = self
    /\ V1' = ClientSendCache
    /\ V7' = [V7 EXCEPT ![self] = ClientWaitCache]
    /\ V10' = V10
    /\ V6' = [V6 EXCEPT ![self] = newClock]
    /\ UNCHANGED <<V11, V8, V9, V5>>

A1(self) ==
    /\ self \in Clients
    /\ V7[self] = ClientWaitCache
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
       /\ V1' = ClientWaitCache
       /\ V7' = [V7 EXCEPT ![self] = Done]
       /\ V10' = [V10 EXCEPT ![self] = message]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

A8(self) ==
    \/ A6(self)
    \/ A2(self)
    \/ A5(self)
    \/ A1(self)

A3(self) ==
    /\ self \in O4
    /\ V7[self] = StorageReceive
    /\ V8[self] < Cardinality(Clients)
    /\ Len(V3[self]) > 0
    /\ LET message == Head(V3[self])
           newClock == merge(inc(V5[self], self), message.clock)
       IN
       /\ message.destination = self
       /\ message.source \in Clients
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = StorageReceive
       /\ V7' = [V7 EXCEPT ![self] = StorageAcknowledge]
       /\ V11' = [V11 EXCEPT ![self] = message.value]
       /\ V8' = [V8 EXCEPT ![self] = @ + 1]
       /\ V9' = [V9 EXCEPT ![self] = message]
       /\ V5' = [V5 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V10, V6>>

A4(self) ==
    /\ self \in O4
    /\ V7[self] = StorageAcknowledge
    /\ V9[self] # Null
    /\ LET message == V9[self]
           newClock == inc(V5[self], self)
       IN
       /\ message.destination = self
       /\ message.source \in Clients
       /\ V3' = [V3 EXCEPT
                    ![message.source] = Append(@,
                        Message(message.source, self, newClock, Ack))]
       /\ V4' = ClockJson(newClock)
       /\ V2' = self
       /\ V1' = StorageAcknowledge
       /\ V7' = [V7 EXCEPT ![self] =
                    IF V8[self] < Cardinality(Clients)
                    THEN StorageReceive ELSE Done]
       /\ V5' = [V5 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V10, V6, V11, V8, V9>>

A9(self) ==
    \/ A3(self)
    \/ A4(self)

A7 ==
    /\ \A self \in ProcSet : V7[self] = Done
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

TypeOK ==
    /\ V3 \in [ProcSet -> Seq(MessageType)]
    /\ V4 \in ClockType
    /\ V2 \in ProcSet \cup {Null}
    /\ V1 \in {Null, ClientStart, ClientWaitDatabase, ClientSendCache,
                ClientWaitCache, StorageReceive, StorageAcknowledge}
    /\ V7 \in [ProcSet ->
                {ClientStart, ClientWaitDatabase, ClientSendCache,
                 ClientWaitCache, StorageReceive, StorageAcknowledge, Done}]
    /\ V10 \in [Clients -> AcknowledgementMessageType \cup {Null}]
    /\ V6 \in [Clients -> ClockType]
    /\ V11 \in [O4 -> Clients \cup {Null}]
    /\ V8 \in [O4 -> Nat]
    /\ V9 \in [O4 -> WriteMessageType \cup {Null}]
    /\ V5 \in [O4 -> ClockType]

O5 == <>(\A self \in ProcSet : V7[self] = Done)

O1 == \A left \in O4 : \A right \in O4 : V11[left] = V11[right]

O2 == <>([]O1)

=================================================
