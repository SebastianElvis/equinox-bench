------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Clients, Database, Cache, Null, Ack

VARIABLES V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5

\* V3  : one FIFO input queue for each host.
\* V4  : the vector clock shown by the trace view.
\* V2  : the host of the last communication event.
\* V1  : the control label shown by the trace view.
\* V7  : control labels for clients and storage services.
\* V10 : last message received by each client.
\* V6  : local vector clocks for clients.
\* V11 : current values at the storage services.
\* V8  : numbers of write messages received by the storage services.
\* V9  : last message received by the storage services.
\* V5  : local vector clocks for the storage services.

O4 == {Database, Cache}
ProcSet == Clients \cup O4
O3 == [host \in ProcSet |-> 0]

ClientSendDatabase == "client-send-database"
ClientWaitDatabaseAck == "client-wait-database-ack"
ClientSendCache == "client-send-cache"
ClientWaitCacheAck == "client-wait-cache-ack"
StorageReceive == "storage-receive"
StorageSendAck == "storage-send-ack"
Done == "done"

O6(clock, host) == [clock EXCEPT ![host] = @ + 1]
inc(clock, host) == O6(clock, host)

O7(a, b) == IF a > b THEN a ELSE b

O8(clockA, clockB) ==
    [host \in ProcSet |-> O7(clockA[host], clockB[host])]
merge(clockA, clockB) == O8(clockA, clockB)

Message(destination, source, clock, value) ==
    [destination |-> destination,
     source      |-> source,
     clock       |-> clock,
     value       |-> value]

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

Init ==
    /\ V3 = [host \in ProcSet |-> <<>>]
    /\ V4 = O3
    /\ V2 = Null
    /\ V1 = Null
    /\ V7 = [host \in ProcSet |->
                IF host \in Clients THEN ClientSendDatabase ELSE StorageReceive]
    /\ V10 = [client \in Clients |-> Null]
    /\ V6 = [client \in Clients |-> O3]
    /\ V11 = [storage \in O4 |-> Null]
    /\ V8 = [storage \in O4 |-> 0]
    /\ V9 = [storage \in O4 |-> Null]
    /\ V5 = [storage \in O4 |-> O3]

SendDatabase(self) ==
    /\ self \in Clients
    /\ V7[self] = ClientSendDatabase
    /\ LET newClock == inc(V6[self], self) IN
       LET message == Message(Database, self, newClock, self) IN
       /\ V3' = [V3 EXCEPT ![Database] = Append(@, message)]
       /\ V4' = newClock
       /\ V2' = self
       /\ V1' = ClientWaitDatabaseAck
       /\ V7' = [V7 EXCEPT ![self] = ClientWaitDatabaseAck]
       /\ V10' = V10
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

A6(self) == SendDatabase(self)

A2(self) ==
    /\ self \in Clients
    /\ V7[self] = ClientWaitDatabaseAck
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self]) IN
       LET newClock == merge(inc(V6[self], self), message.clock) IN
       /\ message.destination = self
       /\ message.source = Database
       /\ message.value = Ack
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V4' = newClock
       /\ V2' = self
       /\ V1' = ClientSendCache
       /\ V7' = [V7 EXCEPT ![self] = ClientSendCache]
       /\ V10' = [V10 EXCEPT ![self] = message]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

A5(self) ==
    /\ self \in Clients
    /\ V7[self] = ClientSendCache
    /\ LET newClock == inc(V6[self], self) IN
       LET message == Message(Cache, self, newClock, self) IN
       /\ V3' = [V3 EXCEPT ![Cache] = Append(@, message)]
       /\ V4' = newClock
       /\ V2' = self
       /\ V1' = ClientWaitCacheAck
       /\ V7' = [V7 EXCEPT ![self] = ClientWaitCacheAck]
       /\ UNCHANGED <<V10, V6, V11, V8, V9, V5>>

A1(self) ==
    /\ self \in Clients
    /\ V7[self] = ClientWaitCacheAck
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self]) IN
       LET newClock == merge(inc(V6[self], self), message.clock) IN
       /\ message.destination = self
       /\ message.source = Cache
       /\ message.value = Ack
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V4' = newClock
       /\ V2' = self
       /\ V1' = Done
       /\ V7' = [V7 EXCEPT ![self] = Done]
       /\ V10' = [V10 EXCEPT ![self] = message]
       /\ V6' = [V6 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V11, V8, V9, V5>>

A8(self) == A6(self) \/ A2(self) \/ A5(self) \/ A1(self)

A3(self) ==
    /\ self \in O4
    /\ V7[self] = StorageReceive
    /\ V3[self] # <<>>
    /\ LET message == Head(V3[self]) IN
       LET newClock == merge(inc(V5[self], self), message.clock) IN
       /\ message.destination = self
       /\ V3' = [V3 EXCEPT ![self] = Tail(@)]
       /\ V4' = newClock
       /\ V2' = self
       /\ V1' = StorageSendAck
       /\ V7' = [V7 EXCEPT ![self] = StorageSendAck]
       /\ V11' = [V11 EXCEPT ![self] = message.value]
       /\ V8' = [V8 EXCEPT ![self] = @ + 1]
       /\ V9' = [V9 EXCEPT ![self] = message]
       /\ V5' = [V5 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V10, V6>>

A4(self) ==
    /\ self \in O4
    /\ V7[self] = StorageSendAck
    /\ V9[self] # Null
    /\ LET newClock == inc(V5[self], self) IN
       LET message == Message(V9[self].source, self, newClock, Ack) IN
       /\ V3' = [V3 EXCEPT ![V9[self].source] = Append(@, message)]
       /\ V4' = newClock
       /\ V2' = self
       /\ V1' = IF V8[self] < 2 THEN StorageReceive ELSE Done
       /\ V7' = [V7 EXCEPT ![self] =
                            IF V8[self] < 2 THEN StorageReceive ELSE Done]
       /\ V5' = [V5 EXCEPT ![self] = newClock]
       /\ UNCHANGED <<V10, V6, V11, V8, V9>>

A9(self) == A3(self) \/ A4(self)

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

O5 == <>(\A self \in ProcSet : V7[self] = Done)

O1 == \A left \in O4 : \A right \in O4 : V11[left] = V11[right]

O2 == <>[]O1

=============================================================================
