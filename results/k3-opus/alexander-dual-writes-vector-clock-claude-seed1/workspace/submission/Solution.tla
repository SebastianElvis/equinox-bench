------------------------------ MODULE Solution ------------------------------
(***************************************************************************)
(* Dual writes to two independent storage services.                        *)
(*                                                                         *)
(* Every client writes its own identifier first to the database and then,  *)
(* only after the database acknowledgement has been received, to the       *)
(* cache.  The two storages have independent FIFO queues, so concurrent    *)
(* clients may be observed in different orders by the database and by the  *)
(* cache.  Nothing repairs that race: it is the point of the model.        *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Clients,        \* the finite set of clients
          Database,       \* the database storage identifier
          Cache,          \* the cache storage identifier
          Null,           \* the distinguished "nothing here" value
          Ack             \* the distinguished acknowledgement value

(***************************************************************************)
(* The storages, and every host that owns a vector clock.                   *)
(***************************************************************************)
O4 == {Database, Cache}          \* Storages

Hosts == Clients \cup O4

(***************************************************************************)
(* Vector clock arithmetic.                                                *)
(***************************************************************************)
O7(a, b) == IF a > b THEN a ELSE b                          \* Max

inc(clock, host) == [clock EXCEPT ![host] = @ + 1]

merge(clockA, clockB) ==
    [h \in DOMAIN clockA |-> O7(clockA[h], clockB[h])]

O6(clock, host) == inc(clock, host)                         \* alias of inc
O8(clockA, clockB) == merge(clockA, clockB)                 \* alias of merge

(***************************************************************************)
(* JSON rendering of a vector clock, used only by the trace variables.     *)
(***************************************************************************)
RECURSIVE JsonFields(_, _)
JsonFields(f, S) ==
    IF S = {}
    THEN ""
    ELSE LET h    == CHOOSE x \in S : TRUE
             rest == JsonFields(f, S \ {h})
         IN "\"" \o ToString(h) \o "\":" \o ToString(f[h])
              \o (IF rest = "" THEN "" ELSE "," \o rest)

ToJson(clock) == "{" \o JsonFields(clock, DOMAIN clock) \o "}"

VARIABLES V3,     \* queues:      per host FIFO message queue
          V4,     \* traceClock:  JSON form of the acting host's clock
          V2,     \* traceHost:   the acting host
          V1,     \* traceLabel:  the acting host's control label
          V7,     \* pc:          control label of every process
          V10,    \* client received message slot
          V6,     \* client local vector clock
          V11,    \* storage current value
          V8,     \* storage receive count
          V9,     \* storage received message slot
          V5      \* storage local vector clock

vars == <<V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5>>

ProcSet == Clients \cup O4

O3 == ProcSet

(***************************************************************************)
(* A message records its destination, its source, the sender's vector      *)
(* clock at the moment of sending, and the transmitted value.              *)
(***************************************************************************)
Message(dst, src, clock, value) ==
    [dest |-> dst, src |-> src, clock |-> clock, value |-> value]

Init == /\ V3  = [h \in Hosts |-> << >>]
        /\ V4  = [h \in Hosts |-> 0]
        /\ V2  = Null
        /\ V1  = Null
        /\ V10 = [self \in Clients |-> Null]
        /\ V6  = [self \in Clients |-> [h \in Hosts |-> 0]]
        /\ V11 = [self \in O4 |-> Null]
        /\ V8  = [self \in O4 |-> 0]
        /\ V9  = [self \in O4 |-> Null]
        /\ V5  = [self \in O4 |-> [h \in Hosts |-> 0]]
        /\ V7  = [self \in ProcSet |-> CASE self \in Clients -> "SendDatabase"
                                         [] self \in O4      -> "ReceiveMessage"]

(***************************************************************************)
(* Client actions.                                                         *)
(***************************************************************************)
A6(self) ==   \* SendDatabase
    /\ V7[self] = "SendDatabase"
    /\ LET clock == inc(V6[self], self)
       IN /\ V6' = [V6 EXCEPT ![self] = clock]
          /\ V3' = [V3 EXCEPT ![Database] =
                        Append(V3[Database], Message(Database, self, clock, self))]
          /\ V2' = self
          /\ V1' = "SendDatabase"
          /\ V4' = ToJson(clock)
    /\ V7' = [V7 EXCEPT ![self] = "ReceiveDatabaseAck"]
    /\ UNCHANGED <<V10, V11, V8, V9, V5>>

A2(self) ==   \* ReceiveDatabaseAck
    /\ V7[self] = "ReceiveDatabaseAck"
    /\ V3[self] # << >>
    /\ LET msg == Head(V3[self])
           clock == merge(inc(V6[self], self), msg.clock)
       IN /\ msg.src = Database
          /\ msg.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
          /\ V10' = [V10 EXCEPT ![self] = msg]
          /\ V6' = [V6 EXCEPT ![self] = clock]
          /\ V2' = self
          /\ V1' = "ReceiveDatabaseAck"
          /\ V4' = ToJson(clock)
    /\ V7' = [V7 EXCEPT ![self] = "SendCache"]
    /\ UNCHANGED <<V11, V8, V9, V5>>

A5(self) ==   \* SendCache
    /\ V7[self] = "SendCache"
    /\ LET clock == inc(V6[self], self)
       IN /\ V6' = [V6 EXCEPT ![self] = clock]
          /\ V3' = [V3 EXCEPT ![Cache] =
                        Append(V3[Cache], Message(Cache, self, clock, self))]
          /\ V2' = self
          /\ V1' = "SendCache"
          /\ V4' = ToJson(clock)
    /\ V7' = [V7 EXCEPT ![self] = "ReceiveCacheAck"]
    /\ UNCHANGED <<V10, V11, V8, V9, V5>>

A1(self) ==   \* ReceiveCacheAck
    /\ V7[self] = "ReceiveCacheAck"
    /\ V3[self] # << >>
    /\ LET msg == Head(V3[self])
           clock == merge(inc(V6[self], self), msg.clock)
       IN /\ msg.src = Cache
          /\ msg.value = Ack
          /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
          /\ V10' = [V10 EXCEPT ![self] = msg]
          /\ V6' = [V6 EXCEPT ![self] = clock]
          /\ V2' = self
          /\ V1' = "ReceiveCacheAck"
          /\ V4' = ToJson(clock)
    /\ V7' = [V7 EXCEPT ![self] = "Done"]
    /\ UNCHANGED <<V11, V8, V9, V5>>

A8(self) == A6(self) \/ A2(self) \/ A5(self) \/ A1(self)

(***************************************************************************)
(* Storage actions.                                                        *)
(***************************************************************************)
A3(self) ==   \* ReceiveMessage
    /\ V7[self] = "ReceiveMessage"
    /\ V3[self] # << >>
    /\ LET msg == Head(V3[self])
           clock == merge(inc(V5[self], self), msg.clock)
       IN /\ V3' = [V3 EXCEPT ![self] = Tail(V3[self])]
          /\ V9' = [V9 EXCEPT ![self] = msg]
          /\ V5' = [V5 EXCEPT ![self] = clock]
          /\ V11' = [V11 EXCEPT ![self] = msg.value]
          /\ V8' = [V8 EXCEPT ![self] = V8[self] + 1]
          /\ V2' = self
          /\ V1' = "ReceiveMessage"
          /\ V4' = ToJson(clock)
    /\ V7' = [V7 EXCEPT ![self] = "SendAck"]
    /\ UNCHANGED <<V10, V6>>

A4(self) ==   \* SendAck
    /\ V7[self] = "SendAck"
    /\ LET dst == V9[self].src
           clock == inc(V5[self], self)
       IN /\ V5' = [V5 EXCEPT ![self] = clock]
          /\ V3' = [V3 EXCEPT ![dst] =
                        Append(V3[dst], Message(dst, self, clock, Ack))]
          /\ V2' = self
          /\ V1' = "SendAck"
          /\ V4' = ToJson(clock)
    /\ V7' = [V7 EXCEPT ![self] = IF V8[self] < 2 THEN "ReceiveMessage" ELSE "Done"]
    /\ UNCHANGED <<V10, V6, V11, V8, V9>>

A9(self) == A3(self) \/ A4(self)

(***************************************************************************)
(* Stuttering once every process is done.                                  *)
(***************************************************************************)
A7 == /\ \A self \in ProcSet : V7[self] = "Done"
      /\ UNCHANGED vars

Next == \/ \E self \in Clients : A8(self)
        \/ \E self \in O4 : A9(self)
        \/ A7

Spec == /\ Init
        /\ [][Next]_vars
        /\ \A self \in Clients : WF_vars(A8(self))
        /\ \A self \in O4 : WF_vars(A9(self))

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)
O5 == <>(\A self \in ProcSet : V7[self] = "Done")            \* Termination

O1 == \A s1, s2 \in O4 : V11[s1] = V11[s2]                   \* Consistent

O2 == <>[]O1                                     \* EventuallyConsistent

(***************************************************************************)
(* Aliases kept for the observable interface.                              *)
(***************************************************************************)
SendDatabase(self) == A6(self)

=============================================================================
