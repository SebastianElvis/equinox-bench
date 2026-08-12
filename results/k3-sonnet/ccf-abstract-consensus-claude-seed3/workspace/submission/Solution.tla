---- MODULE Solution ----
(* Abstract, atomic-inspection model of committed-log propagation among a
   fixed set of servers.  Logs are finite sequences drawn from a strictly
   totally ordered set of terms whose least element is StartTerm.  Servers
   only ever grow their logs by suffix extension, and the model guarantees
   (as an emergent invariant, not an explicit guard) that all logs remain
   pairwise prefix-comparable. *)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    Servers,        \* the finite set of servers
    Terms,          \* the (finite, for model checking) set of terms
    StartTerm       \* the least term

ASSUME StartTerm \in Terms

VARIABLE V1

vars == V1

----------------------------------------------------------------------------
(* Bounded finite-sequence machinery.  TLC cannot enumerate the (infinite)
   full set Seq(Terms); MaxLogLen caps the log length explored during model
   checking without altering the shape of the transition relation - the
   bound is simply large enough that it is never the binding constraint on
   any of the reachable initial lengths {0,2,4}. *)
MaxLogLen == 6

RECURSIVE BoundedSeqs(_, _)
BoundedSeqs(S, n) ==
    IF n <= 0
    THEN {<<>>}
    ELSE BoundedSeqs(S, n - 1) \cup
         { s \o <<t>> : s \in BoundedSeqs(S, n - 1), t \in S }

IsPrefix(s, t) == Len(s) <= Len(t) /\ SubSeq(t, 1, Len(s)) = s

----------------------------------------------------------------------------
TypeOK == V1 \in [Servers -> Seq(Terms)]

InitialLogs ==
    [Servers -> { <<>>,
                  <<StartTerm, StartTerm>>,
                  <<StartTerm, StartTerm, StartTerm, StartTerm>> }]

Init == V1 \in InitialLogs

----------------------------------------------------------------------------
(* Copy(i): i adopts a nonempty prefix of the suffix it is missing relative
   to some strictly longer log j. *)
Copy(i) ==
    \E j \in Servers :
        /\ Len(V1[j]) > Len(V1[i])
        /\ \E k \in 1..(Len(V1[j]) - Len(V1[i])) :
             V1' = [V1 EXCEPT ![i] =
                       V1[i] \o SubSeq(V1[j], Len(V1[i]) + 1, Len(V1[i]) + k)]

(* Extend(i): i, being at least as long as every other server, appends an
   arbitrary finite sequence of terms.  Constructive (suffix-appending)
   form. *)
Extend(i) ==
    /\ \A j \in Servers : Len(V1[i]) >= Len(V1[j])
    /\ \E seq \in BoundedSeqs(Terms, MaxLogLen - Len(V1[i])) :
         V1' = [V1 EXCEPT ![i] = V1[i] \o seq]

(* ExtendAxiom(i): the equivalent, purely relational, prefix-based form of
   Extend(i): i's new log is any log of which the old log is a prefix. *)
ExtendAxiom(i) ==
    /\ \A j \in Servers : Len(V1[i]) >= Len(V1[j])
    /\ \E newLog \in BoundedSeqs(Terms, MaxLogLen) :
         /\ IsPrefix(V1[i], newLog)
         /\ V1' = [V1 EXCEPT ![i] = newLog]

(* CopyMaxAndExtend(i): i's log is replaced wholesale by one of the globally
   longest logs, followed by an arbitrary finite sequence.  Constructive
   form. *)
CopyMaxAndExtend(i) ==
    \E j \in Servers :
        /\ \A k \in Servers : Len(V1[j]) >= Len(V1[k])
        /\ \E seq \in BoundedSeqs(Terms, MaxLogLen - Len(V1[j])) :
             V1' = [V1 EXCEPT ![i] = V1[j] \o seq]

(* CopyMaxAndExtendAxiom(i): the equivalent relational form. *)
CopyMaxAndExtendAxiom(i) ==
    \E j \in Servers :
        /\ \A k \in Servers : Len(V1[j]) >= Len(V1[k])
        /\ \E newLog \in BoundedSeqs(Terms, MaxLogLen) :
             /\ IsPrefix(V1[j], newLog)
             /\ V1' = [V1 EXCEPT ![i] = newLog]

Next ==
    \E i \in Servers :
        \/ Copy(i)
        \/ ExtendAxiom(i)
        \/ CopyMaxAndExtendAxiom(i)

AbsSpec == Init /\ [][Next]_vars

----------------------------------------------------------------------------
(* Properties. *)

NoConflicts ==
    \A s, t \in Servers : IsPrefix(V1[s], V1[t]) \/ IsPrefix(V1[t], V1[s])

AppendOnlyProp == [](\A s \in Servers : IsPrefix(V1[s], V1'[s]))

EquivExtendProp == [](\A i \in Servers : Extend(i) <=> ExtendAxiom(i))

EquivCopyMaxAndExtendProp ==
    [](\A i \in Servers : CopyMaxAndExtend(i) <=> CopyMaxAndExtendAxiom(i))

====
