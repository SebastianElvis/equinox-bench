------------------------------ MODULE Solution ------------------------------
(***************************************************************************)
(* Specification of an allocator that manages a finite set of resources:   *)
(* - Clients may request sets of resources whenever all of their previous  *)
(*   requests have been satisfied and they hold no resource.               *)
(* - Requests may be filled in several pieces, and resources may be        *)
(*   returned even before the entire request has been satisfied.  Clients  *)
(*   are only obliged to return resources once they have obtained all of   *)
(*   the resources they asked for.                                         *)
(* - The allocator keeps a schedule (a sequence) of the clients that have  *)
(*   outstanding requests.  Allocation may occur out of schedule order,    *)
(*   but a client may receive a resource only if no client scheduled       *)
(*   before it still requests that resource.                               *)
(***************************************************************************)
EXTENDS FiniteSets, Sequences, Naturals, TLC

CONSTANTS
  Clients,      (* the set of all clients   *)
  Resources     (* the set of all resources *)

SchedulingAllocatorAssumptions ==
  /\ IsFiniteSet(Clients)
  /\ IsFiniteSet(Resources)

ASSUME SchedulingAllocatorAssumptions

VARIABLES
  V3,           (* set of outstanding requests, per client *)
  V1,           (* set of resources allocated to a client  *)
  V2            (* schedule: sequence of clients           *)

(***************************************************************************)
(* Type correctness: requests and allocations are sets of resources        *)
(* indexed by clients, the schedule is a sequence of clients.              *)
(***************************************************************************)
O13 ==
  /\ V3 \in [Clients -> SUBSET Resources]
  /\ V1 \in [Clients -> SUBSET Resources]
  /\ V2 \in Seq(Clients)

(***************************************************************************)
(* The set of all sequences that enumerate the (finite) set S without      *)
(* repetition, i.e. all permutations of S written as sequences.            *)
(***************************************************************************)
O8(S) ==
  LET perms[ss \in SUBSET S] ==
        IF ss = {}
        THEN { << >> }
        ELSE LET ps == [ x \in ss |->
                          { Append(sq,x) : sq \in perms[ss \ {x}] } ]
             IN  UNION { ps[x] : x \in ss }
  IN  perms[S]

(***************************************************************************)
(* The sequence obtained from seq by removing the element at position i.   *)
(***************************************************************************)
O5(seq,i) == SubSeq(seq, 1, i-1) \o SubSeq(seq, i+1, Len(seq))

(***************************************************************************)
(* The resources that are not allocated to any client.                     *)
(***************************************************************************)
O15 == Resources \ (UNION {V1[c] : c \in Clients})

(***************************************************************************)
(* The range of a function -- in particular, of a sequence.                *)
(***************************************************************************)
O10(f) == { f[x] : x \in DOMAIN f }

(***************************************************************************)
(* The clients that have outstanding requests but are not yet scheduled.   *)
(***************************************************************************)
O16 == { c \in Clients : V3[c] # {} /\ c \notin O10(V2) }

-----------------------------------------------------------------------------

(***************************************************************************)
(* Initially, no resources have been requested or allocated, and the       *)
(* schedule is empty.                                                      *)
(***************************************************************************)
Init ==
  /\ V3 = [c \in Clients |-> {}]
  /\ V1 = [c \in Clients |-> {}]
  /\ V2 = << >>

(***************************************************************************)
(* A client c may request the nonempty set S of resources provided that    *)
(* all of its previous requests have been satisfied and that it doesn't    *)
(* hold any resources.                                                     *)
(***************************************************************************)
A2(c,S) ==
  /\ V3[c] = {}
  /\ V1[c] = {}
  /\ S # {}
  /\ V3' = [V3 EXCEPT ![c] = S]
  /\ UNCHANGED <<V1,V2>>

(***************************************************************************)
(* Allocation of a nonempty set S of available resources to a client that  *)
(* requests them.  The client must appear in the schedule, and no client   *)
(* scheduled earlier may request any of the resources in S.  The client is *)
(* removed from the schedule exactly when the allocation completes its     *)
(* request.                                                                *)
(***************************************************************************)
A1(c,S) ==
  /\ S # {}
  /\ S \subseteq O15 \cap V3[c]
  /\ \E i \in DOMAIN V2 :
        /\ V2[i] = c
        /\ \A j \in 1..i-1 : V3[V2[j]] \cap S = {}
        /\ V2' = IF S = V3[c] THEN O5(V2,i) ELSE V2
  /\ V1' = [V1 EXCEPT ![c] = @ \cup S]
  /\ V3' = [V3 EXCEPT ![c] = @ \ S]

(***************************************************************************)
(* A client c returns a nonempty set S of resources that it holds.         *)
(***************************************************************************)
A3(c,S) ==
  /\ S # {}
  /\ S \subseteq V1[c]
  /\ V1' = [V1 EXCEPT ![c] = @ \ S]
  /\ UNCHANGED <<V3,V2>>

(***************************************************************************)
(* Append the (as yet unscheduled) clients that have pending requests to   *)
(* the schedule, in an arbitrary order.                                    *)
(***************************************************************************)
A4 ==
  /\ O16 # {}
  /\ \E sq \in O8(O16) : V2' = V2 \o sq
  /\ UNCHANGED <<V3,V1>>

Next ==
  \/ \E c \in Clients, S \in SUBSET Resources :
        A2(c,S) \/ A1(c,S) \/ A3(c,S)
  \/ A4

(***************************************************************************)
(* Fairness: clients that hold resources and whose requests have been      *)
(* satisfied must return them, the allocator must eventually serve every   *)
(* client that can be served, and the schedule must eventually be          *)
(* extended.                                                               *)
(***************************************************************************)
O7 ==
  /\ \A c \in Clients : WF_<<V3,V1,V2>>(A3(c, V1[c]))
  /\ \A c \in Clients :
        WF_<<V3,V1,V2>>(\E S \in SUBSET Resources : A1(c,S))
  /\ WF_<<V3,V1,V2>>(A4)

O1 == Init /\ [][Next]_<<V3,V1,V2>> /\ O7

-----------------------------------------------------------------------------

(***************************************************************************)
(* Resources are allocated to at most one client at a time.                *)
(***************************************************************************)
O11 ==
  \A c1,c2 \in Clients : c1 # c2 => V1[c1] \cap V1[c2] = {}

(***************************************************************************)
(* The clients that do not appear in the schedule.                         *)
(***************************************************************************)
O2 == Clients \ O10(V2)

(***************************************************************************)
(* The resources that the client scheduled at position i may still hope    *)
(* to obtain: the currently available ones, those held or requested by     *)
(* clients scheduled before it, and those held by unscheduled clients.     *)
(***************************************************************************)
O9(i) ==
  O15
  \cup (UNION {V1[V2[j]] \cup V3[V2[j]] : j \in 1..i-1})
  \cup (UNION {V1[c] : c \in O2})

(***************************************************************************)
(* The main invariant of the allocator: scheduled clients have pending     *)
(* requests, a scheduled client never holds a resource requested by a      *)
(* client scheduled before it, and the request of every scheduled client   *)
(* can eventually be satisfied from the resources that its predecessors    *)
(* in the schedule will release.                                           *)
(***************************************************************************)
O14 ==
  /\ \A i \in DOMAIN V2 :
        /\ V3[V2[i]] # {}
        /\ \A j \in 1..i-1 : V1[V2[i]] \cap V3[V2[j]] = {}
  /\ \A i \in DOMAIN V2 : V3[V2[i]] \subseteq O9(i)

-----------------------------------------------------------------------------

(***************************************************************************)
(* Liveness properties.                                                    *)
(***************************************************************************)

(* Clients whose requests have been satisfied eventually return their
   resources. *)
O4 ==
  \A c \in Clients : V3[c] = {} /\ V1[c] # {} ~> V1[c] = {}

(* Every requested resource is eventually allocated. *)
O3 ==
  \A c \in Clients, r \in Resources : r \in V3[c] ~> r \in V1[c]

(* Every client is infinitely often free of pending requests. *)
O6 ==
  \A c \in Clients : []<>(V3[c] = {})

(***************************************************************************)
(* Symmetry: the specification is symmetric with respect to permutations   *)
(* of the resources (but not of the clients, which are ordered by the      *)
(* schedule).                                                              *)
(***************************************************************************)
O12 == Permutations(Resources)

=============================================================================
