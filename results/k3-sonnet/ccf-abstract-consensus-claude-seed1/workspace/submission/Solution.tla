---------------------------- MODULE Solution ----------------------------
(* Abstract behavioral model of append-only, prefix-consistent server logs.
   Each server holds a finite sequence of Terms; the sole action set copies
   or extends logs while preserving pairwise prefix comparability. *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    Servers,        \* finite set of server identifiers
    Terms,          \* strictly totally ordered set of terms
    StartTerm       \* the least element of Terms

ASSUME Servers # {}
ASSUME StartTerm \in Terms

VARIABLES V1

----------------------------------------------------------------------------
(* Internal helpers - not part of the observable interface. *)

\* The domain of "any finite sequence of terms" appended by Extend-style
\* actions. Overridden by a bounded operator in the model-checking
\* configuration.
TermSeqs == Seq(Terms)

\* The domain of "any finite sequence of terms with base as a prefix" used
\* by the prefix-based (Axiom) action forms; mathematically independent of
\* base, but its bounded override below scales with base's length so that
\* it stays in lock-step with TermSeqs. Overridden in the model-checking
\* configuration.
TermSeqsFrom(base) == Seq(Terms)

\* Small, explicitly bounded stand-ins used only via CONSTANT-overrides in
\* Solution.cfg so that TLC can enumerate them; both bound the appended
\* portion to length 0..2, keeping the two overrides in agreement.
BoundedTermSeqs == UNION {[1..n -> Terms] : n \in 0..2}
BoundedTermSeqsFrom(base) == UNION {[1..n -> Terms] : n \in 0..(Len(base) + 2)}

\* s is a (possibly improper) prefix of t.
IsPrefix(s, t) == /\ Len(s) <= Len(t)
                   /\ \A k \in 1..Len(s) : s[k] = t[k]

\* The length of a globally longest log in the current state.
MaxLogLen == LET Lens == {Len(V1[j]) : j \in Servers}
             IN CHOOSE m \in Lens : \A l \in Lens : l <= m

\* Explicit, finite set of legal per-server initial logs: length 0, 2, or 4,
\* every entry equal to StartTerm.
InitLog == { [k \in 1..n |-> StartTerm] : n \in {0, 2, 4} }

\* Bound used only to keep TLC's reachable state space finite; it does not
\* change the meaning of any exposed operator.
StateConstraint == \A s \in Servers : Len(V1[s]) <= 6

----------------------------------------------------------------------------
(* Observable interface. *)

TypeOK == V1 \in [Servers -> Seq(Terms)]

InitialLogs == [Servers -> InitLog]

Init == V1 \in InitialLogs

\* Copy(i): i adopts a nonempty prefix of the suffix that a strictly longer
\* log j has beyond i's current length.
Copy(i) ==
    \E j \in Servers :
        /\ Len(V1[j]) > Len(V1[i])
        /\ \E k \in (Len(V1[i]) + 1)..Len(V1[j]) :
              V1' = [V1 EXCEPT ![i] = V1[i] \o SubSeq(V1[j], Len(V1[i]) + 1, k)]

\* Extend(i): a server whose log is at least as long as every other log may
\* append any finite sequence of terms.
Extend(i) ==
    /\ \A j \in Servers : Len(V1[i]) >= Len(V1[j])
    /\ \E ext \in TermSeqs :
          V1' = [V1 EXCEPT ![i] = V1[i] \o ext]

\* ExtendAxiom(i): the equivalent prefix-based relational form of Extend(i).
ExtendAxiom(i) ==
    /\ \A j \in Servers : Len(V1[i]) >= Len(V1[j])
    /\ \E newLog \in TermSeqsFrom(V1[i]) :
          /\ IsPrefix(V1[i], newLog)
          /\ V1' = [V1 EXCEPT ![i] = newLog]

\* CopyMaxAndExtend(i): i's log becomes a globally longest log followed by
\* any finite sequence of terms.
CopyMaxAndExtend(i) ==
    \E j \in Servers :
        /\ Len(V1[j]) = MaxLogLen
        /\ \E ext \in TermSeqs :
              V1' = [V1 EXCEPT ![i] = V1[j] \o ext]

\* CopyMaxAndExtendAxiom(i): the equivalent prefix-based relational form.
CopyMaxAndExtendAxiom(i) ==
    \E j \in Servers :
        /\ Len(V1[j]) = MaxLogLen
        /\ \E newLog \in TermSeqsFrom(V1[j]) :
              /\ IsPrefix(V1[j], newLog)
              /\ V1' = [V1 EXCEPT ![i] = newLog]

Next == \E i \in Servers : Copy(i) \/ ExtendAxiom(i) \/ CopyMaxAndExtendAxiom(i)

AbsSpec == Init /\ [][Next]_V1

----------------------------------------------------------------------------
(* Properties. *)

\* Every individual log only ever grows by suffix extension.
AppendOnlyProp == [][\A s \in Servers : IsPrefix(V1[s], V1'[s])]_V1

\* Every pair of logs is prefix comparable.
NoConflicts == \A s1, s2 \in Servers : IsPrefix(V1[s1], V1[s2]) \/ IsPrefix(V1[s2], V1[s1])

\* Extend and its prefix-based relational form coincide.
EquivExtendProp == [][\A i \in Servers : Extend(i) <=> ExtendAxiom(i)]_V1

\* CopyMaxAndExtend and its prefix-based relational form coincide.
EquivCopyMaxAndExtendProp == [][\A i \in Servers : CopyMaxAndExtend(i) <=> CopyMaxAndExtendAxiom(i)]_V1

============================================================================
