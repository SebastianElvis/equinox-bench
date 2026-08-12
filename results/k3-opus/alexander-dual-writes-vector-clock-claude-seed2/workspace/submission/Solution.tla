-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Dual write: every client writes its own value first to the database and *)
(* then, only after the database acknowledgement has been received, to the *)
(* cache.  The two storages are reached through independent FIFO queues,   *)
(* so concurrent clients may be observed in different orders by the two    *)
(* storages.  Every host carries a vector clock that is incremented on     *)
(* every send and receive and merged pointwise on every receive.           *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Clients, Database, Cache, Null, Ack

(* The two independent storage services. *)
O4 == {Database, Cache}

(* Every host that owns a queue and a vector clock. *)
Hosts == Clients \cup O4

(* Pointwise maximum of two clock entries. *)
O7(a, b) == IF a > b THEN a ELSE b

(* Merge two vector clocks by taking maxima componentwise. *)
O8(clockA, clockB) == [h \in DOMAIN clockA |-> O7(clockA[h], clockB[h])]
merge(clockA, clockB) == O8(clockA, clockB)

(* Increment the component of host in clock. *)
O6(clock, host) == [clock EXCEPT ![host] = @ + 1]
inc(clock, host) == O6(clock, host)

(* The all zero vector clock. *)
ZeroClock == [h \in Hosts |-> 0]

(* A message on a queue. *)
Message(dest, source, clock, value) ==
    [dest |-> dest, source |-> source, clock |-> clock, value |-> value]

(* Some fixed enumeration of the hosts, used only for rendering. *)
HostOrder ==
    CHOOSE f \in [1..Cardinality(Hosts) -> Hosts] :
        \A i, j \in 1..Cardinality(Hosts) : i # j => f[i] # f[j]

(***************************************************************************)
(* The JSON object rendering of a vector clock, used by the trace          *)
(* visualization variables.  The local Json module is not shipped with     *)
(* this package, so the rendering is spelled out here; it is a             *)
(* deterministic function of the clock and therefore does not change the   *)
(* behaviour of the system.                                                *)
(***************************************************************************)
ToJson(clock) ==
    LET n == Cardinality(Hosts)
        RECURSIVE Body(_)
        Body(i) == IF i > n
                   THEN ""
                   ELSE (IF i > 1 THEN "," ELSE "")
                          \o "\"" \o ToString(HostOrder[i]) \o "\":"
                          \o ToString(clock[HostOrder[i]])
                          \o Body(i + 1)
    IN "{" \o Body(1) \o "}"

VARIABLES
    V3,   (* queues:        host |-> FIFO sequence of messages           *)
    V4,   (* trace clock:   JSON form of the acting host's local clock   *)
    V2,   (* trace host:    the host that performed the last step        *)
    V1,   (* trace label:   the control label of the last step           *)
    V7,   (* client |-> last received message                            *)
    V10,  (* client |-> local vector clock                               *)
    V6,   (* storage |-> last received message                           *)
    V11,  (* storage |-> current value                                   *)
    V8,   (* storage |-> number of received messages                     *)
    V9,   (* storage |-> local vector clock                              *)
    V5    (* process |-> control label                                   *)

O3 == << V3, V4, V2, V1, V7, V10, V6, V11, V8, V9, V5 >>
vars == O3

ProcSet == Clients \cup O4

Init ==
    /\ V3  = [h \in Hosts |-> << >>]
    /\ V4  = ZeroClock
    /\ V2  = Null
    /\ V1  = Null
    /\ V7  = [c \in Clients |-> Null]
    /\ V10 = [c \in Clients |-> ZeroClock]
    /\ V6  = [s \in O4 |-> Null]
    /\ V11 = [s \in O4 |-> Null]
    /\ V8  = [s \in O4 |-> 0]
    /\ V9  = [s \in O4 |-> ZeroClock]
    /\ V5  = [p \in ProcSet |-> IF p \in Clients THEN "A6" ELSE "A3"]

(***************************************************************************)
(* Clients.                                                                *)
(***************************************************************************)

(* Write this client's own value to the database. *)
A6(self) ==
    /\ V5[self] = "A6"
    /\ LET c == O6(V10[self], self)
       IN /\ V3'  = [V3 EXCEPT ![Database] =
                        Append(@, Message(Database, self, c, self))]
          /\ V10' = [V10 EXCEPT ![self] = c]
          /\ V4'  = ToJson(c)
    /\ V2' = self
    /\ V1' = "A6"
    /\ V5' = [V5 EXCEPT ![self] = "A2"]
    /\ UNCHANGED << V7, V6, V11, V8, V9 >>

SendDatabase(self) == A6(self)

(* Wait for the database acknowledgement. *)
A2(self) ==
    /\ V5[self] = "A2"
    /\ V3[self] # << >>
    /\ LET msg == Head(V3[self])
           c   == O8(O6(V10[self], self), Head(V3[self]).clock)
       IN /\ msg.source = Database
          /\ msg.value  = Ack
          /\ V3'  = [V3 EXCEPT ![self] = Tail(@)]
          /\ V7'  = [V7 EXCEPT ![self] = msg]
          /\ V10' = [V10 EXCEPT ![self] = c]
          /\ V4'  = ToJson(c)
    /\ V2' = self
    /\ V1' = "A2"
    /\ V5' = [V5 EXCEPT ![self] = "A5"]
    /\ UNCHANGED << V6, V11, V8, V9 >>

(* Only now write the very same value to the cache. *)
A5(self) ==
    /\ V5[self] = "A5"
    /\ LET c == O6(V10[self], self)
       IN /\ V3'  = [V3 EXCEPT ![Cache] =
                        Append(@, Message(Cache, self, c, self))]
          /\ V10' = [V10 EXCEPT ![self] = c]
          /\ V4'  = ToJson(c)
    /\ V2' = self
    /\ V1' = "A5"
    /\ V5' = [V5 EXCEPT ![self] = "A1"]
    /\ UNCHANGED << V7, V6, V11, V8, V9 >>

(* Wait for the cache acknowledgement, then the client is done. *)
A1(self) ==
    /\ V5[self] = "A1"
    /\ V3[self] # << >>
    /\ LET msg == Head(V3[self])
           c   == O8(O6(V10[self], self), Head(V3[self]).clock)
       IN /\ msg.source = Cache
          /\ msg.value  = Ack
          /\ V3'  = [V3 EXCEPT ![self] = Tail(@)]
          /\ V7'  = [V7 EXCEPT ![self] = msg]
          /\ V10' = [V10 EXCEPT ![self] = c]
          /\ V4'  = ToJson(c)
    /\ V2' = self
    /\ V1' = "A1"
    /\ V5' = [V5 EXCEPT ![self] = "Done"]
    /\ UNCHANGED << V6, V11, V8, V9 >>

A8(self) == A6(self) \/ A2(self) \/ A5(self) \/ A1(self)

(***************************************************************************)
(* Storages.                                                               *)
(***************************************************************************)

(* Receive the head message and overwrite the single stored value. *)
A3(self) ==
    /\ V5[self] = "A3"
    /\ V3[self] # << >>
    /\ LET msg == Head(V3[self])
           c   == O8(O6(V9[self], self), Head(V3[self]).clock)
       IN /\ V3'  = [V3 EXCEPT ![self] = Tail(@)]
          /\ V6'  = [V6 EXCEPT ![self] = msg]
          /\ V11' = [V11 EXCEPT ![self] = msg.value]
          /\ V9'  = [V9 EXCEPT ![self] = c]
          /\ V4'  = ToJson(c)
    /\ V8' = [V8 EXCEPT ![self] = @ + 1]
    /\ V2' = self
    /\ V1' = "A3"
    /\ V5' = [V5 EXCEPT ![self] = "A4"]
    /\ UNCHANGED << V7, V10 >>

(* Acknowledge to the source of the last received message. *)
A4(self) ==
    /\ V5[self] = "A4"
    /\ LET c    == O6(V9[self], self)
           dest == V6[self].source
       IN /\ V3' = [V3 EXCEPT ![dest] =
                       Append(@, Message(dest, self, c, Ack))]
          /\ V9' = [V9 EXCEPT ![self] = c]
          /\ V4' = ToJson(c)
    /\ V2' = self
    /\ V1' = "A4"
    /\ V5' = [V5 EXCEPT ![self] = IF V8[self] < 2 THEN "A3" ELSE "Done"]
    /\ UNCHANGED << V7, V10, V6, V11, V8 >>

A9(self) == A3(self) \/ A4(self)

(***************************************************************************)
(* Stuttering once every process has terminated.                           *)
(***************************************************************************)
A7 ==
    /\ \A self \in ProcSet : V5[self] = "Done"
    /\ UNCHANGED O3

Next ==
    \/ (\E self \in Clients : A8(self))
    \/ (\E self \in O4 : A9(self))
    \/ A7

Spec ==
    /\ Init
    /\ [][Next]_O3
    /\ \A self \in Clients : WF_O3(A8(self))
    /\ \A self \in O4 : WF_O3(A9(self))

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

(* A sanity check on the shape of the state. *)
TypeOK ==
    /\ DOMAIN V3 = Hosts
    /\ \A h \in Hosts :
          \A i \in 1..Len(V3[h]) :
             LET m == V3[h][i]
             IN /\ DOMAIN m = {"dest", "source", "clock", "value"}
                /\ m.dest \in Hosts
                /\ m.source \in Hosts
                /\ DOMAIN m.clock = Hosts
                /\ \A k \in Hosts : m.clock[k] \in Nat
                /\ m.value \in Clients \cup {Ack}
    /\ V2 \in Hosts \cup {Null}
    /\ V1 \in {Null, "A6", "A2", "A5", "A1", "A3", "A4"}
    /\ DOMAIN V7 = Clients
    /\ DOMAIN V10 = Clients
    /\ \A c \in Clients :
          /\ DOMAIN V10[c] = Hosts
          /\ \A k \in Hosts : V10[c][k] \in Nat
    /\ DOMAIN V6 = O4
    /\ DOMAIN V11 = O4
    /\ DOMAIN V8 = O4
    /\ DOMAIN V9 = O4
    /\ \A s \in O4 :
          /\ V11[s] \in Clients \cup {Null}
          /\ V8[s] \in 0..2
          /\ DOMAIN V9[s] = Hosts
          /\ \A k \in Hosts : V9[s][k] \in Nat
    /\ V5 \in [ProcSet -> {"A6", "A2", "A5", "A1", "A3", "A4", "Done"}]

(* Every client and every storage eventually terminates. *)
O5 == <>(\A self \in ProcSet : V5[self] = "Done")

(* All storages currently hold the same value. *)
O1 == \A s1, s2 \in O4 : V11[s1] = V11[s2]

(* Eventually the storages agree forever.  The dual write race breaks this. *)
O2 == <>[]O1

=================================================================================
