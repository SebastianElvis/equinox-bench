---------------------------- MODULE Solution ----------------------------
(* Abstract model of servers maintaining committed logs of terms.        *)
(* Communication is modeled as atomic, whole-log inspection and copying. *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    Servers,    \* the (finite) set of servers
    Terms,      \* the (finite, strictly totally ordered) set of terms
    StartTerm   \* the least element of Terms

ASSUME IsFiniteSet(Servers) /\ Servers # {}
ASSUME IsFiniteSet(Terms) /\ StartTerm \in Terms

VARIABLE V1

vars == <<V1>>

----------------------------------------------------------------------------
(* Bounding constants used only to keep single-step branching finite for  *)
(* model checking.  They do not restrict what the abstract system may do *)
(* in principle -- Copy(i) already offers only finitely many successors, *)
(* and the state space explored by TLC is separately bounded by the      *)
(* CONSTRAINT declared in the .cfg file.                                 *)
MaxAppend == 2

----------------------------------------------------------------------------
(* Generic helpers on finite sequences. *)

IsPrefix(s, t) == /\ Len(s) <= Len(t)
                   /\ SubSeq(t, 1, Len(s)) = s

BoundedTermSeqs(n) == UNION {[1..k -> Terms] : k \in 0..n}

StartLog(n) == [k \in 1..n |-> StartTerm]

----------------------------------------------------------------------------
TypeOK == V1 \in [Servers -> Seq(Terms)]

InitialLogs == [Servers -> {StartLog(0), StartLog(2), StartLog(4)}]

Init == V1 \in InitialLogs

----------------------------------------------------------------------------
(* Copy(i): i adopts a nonempty prefix of the suffix it is missing        *)
(* relative to some strictly longer log.                                  *)
Copy(i) ==
    \E j \in Servers :
        /\ Len(V1[j]) > Len(V1[i])
        /\ \E k \in 1..(Len(V1[j]) - Len(V1[i])) :
             V1' = [V1 EXCEPT ![i] =
                        V1[i] \o SubSeq(V1[j], Len(V1[i]) + 1, Len(V1[i]) + k)]

----------------------------------------------------------------------------
(* Extend(i): a server whose log is at least as long as every other log   *)
(* may append any finite term sequence.  ExtendChoices(i) is the (bounded,*)
(* for model checking) set of resulting logs Extend(i) may produce.       *)
ExtendGuard(i) == \A j \in Servers : Len(V1[i]) >= Len(V1[j])

ExtendChoices(i) == {V1[i] \o ts : ts \in BoundedTermSeqs(MaxAppend)}

Extend(i) ==
    /\ ExtendGuard(i)
    /\ \E w \in ExtendChoices(i) : V1' = [V1 EXCEPT ![i] = w]

(* ExtendAxiom(i): the equivalent prefix-based (relational) formulation:  *)
(* i's new log is any log having its old log as a prefix.                 *)
ExtendAxiomChoices(i) ==
    UNION {{w \in [1..len -> Terms] : IsPrefix(V1[i], w)} :
                len \in Len(V1[i])..(Len(V1[i]) + MaxAppend)}

ExtendAxiom(i) ==
    /\ ExtendGuard(i)
    /\ \E w \in ExtendAxiomChoices(i) : V1' = [V1 EXCEPT ![i] = w]

EquivExtendProp == \A i \in Servers : ExtendChoices(i) = ExtendAxiomChoices(i)

----------------------------------------------------------------------------
(* CopyMaxAndExtend(i): i's log becomes a globally longest log followed   *)
(* by any finite term sequence.                                           *)
MaxLenServers == {j \in Servers : \A k \in Servers : Len(V1[j]) >= Len(V1[k])}

CMEChoices(i) ==
    UNION {{V1[j] \o ts : ts \in BoundedTermSeqs(MaxAppend)} : j \in MaxLenServers}

CopyMaxAndExtend(i) ==
    \E w \in CMEChoices(i) : V1' = [V1 EXCEPT ![i] = w]

(* CopyMaxAndExtendAxiom(i): the equivalent prefix-based (relational)      *)
(* formulation: i's new log has some globally longest log as a prefix.     *)
CMEAxiomChoices(i) ==
    UNION {UNION {{w \in [1..len -> Terms] : IsPrefix(V1[j], w)} :
                       len \in Len(V1[j])..(Len(V1[j]) + MaxAppend)} :
                j \in MaxLenServers}

CopyMaxAndExtendAxiom(i) ==
    \E j \in MaxLenServers :
        \E len \in Len(V1[j])..(Len(V1[j]) + MaxAppend) :
            \E w \in [1..len -> Terms] :
                /\ IsPrefix(V1[j], w)
                /\ V1' = [V1 EXCEPT ![i] = w]

EquivCopyMaxAndExtendProp == \A i \in Servers : CMEChoices(i) = CMEAxiomChoices(i)

----------------------------------------------------------------------------
Next ==
    \E i \in Servers :
        \/ Copy(i)
        \/ ExtendAxiom(i)
        \/ CopyMaxAndExtendAxiom(i)

AbsSpec == Init /\ [][Next]_vars

----------------------------------------------------------------------------
(* Every individual log only grows by suffix extension. *)
AppendOnlyProp == [][\A s \in Servers : IsPrefix(V1[s], V1'[s])]_vars

(* Every pair of logs is prefix-comparable (no conflicting entries). *)
NoConflicts == \A s, t \in Servers : IsPrefix(V1[s], V1[t]) \/ IsPrefix(V1[t], V1[s])

----------------------------------------------------------------------------
(* Bounds the state space explored by TLC; does not restrict AbsSpec. *)
StateConstraint == \A s \in Servers : Len(V1[s]) <= 6

=============================================================================
