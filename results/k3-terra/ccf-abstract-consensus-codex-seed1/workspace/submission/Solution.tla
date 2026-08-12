----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets, Naturals, Sequences

CONSTANTS NodeOne, NodeTwo, NodeThree, Servers, Terms, StartTerm

ASSUME /\ IsFiniteSet(Servers)
       /\ StartTerm \in Terms

VARIABLE V1

vars == <<V1>>

MCServers == {NodeOne, NodeTwo, NodeThree}
MCStartTerm == 0
MCTerms == 0..1
MCSeq(S) == UNION {[1..n -> S] : n \in 0..5}
MCTypeOK == V1 \in [MCServers -> MCSeq(MCTerms)]

IsPrefix(s, t) ==
    /\ Len(s) <= Len(t)
    /\ \A p \in 1..Len(s) : s[p] = t[p]

IsLongest(i) ==
    \A j \in Servers : Len(V1[j]) <= Len(V1[i])

TypeOK == V1 \in [Servers -> Seq(Terms)]

InitialLogs ==
    {s \in Seq({StartTerm}) : Len(s) \in {0, 2, 4}}

Init ==
    V1 \in [Servers -> InitialLogs]

Copy(i) ==
    /\ i \in Servers
    /\ \E j \in Servers :
        /\ Len(V1[i]) < Len(V1[j])
        /\ IsPrefix(V1[i], V1[j])
        /\ \E n \in (Len(V1[i]) + 1)..Len(V1[j]) :
            /\ V1' = [V1 EXCEPT ![i] =
                V1[i] \o SubSeq(V1[j], Len(V1[i]) + 1, n)]
            /\ V1' \in [Servers -> Seq(Terms)]

Extend(i) ==
    /\ i \in Servers
    /\ IsLongest(i)
    /\ \E suffix \in Seq(Terms) :
        /\ V1' = [V1 EXCEPT ![i] = V1[i] \o suffix]
        /\ V1' \in [Servers -> Seq(Terms)]

ExtendAxiom(i) ==
    /\ i \in Servers
    /\ IsLongest(i)
    /\ \E newLog \in Seq(Terms) :
        /\ IsPrefix(V1[i], newLog)
        /\ V1' = [V1 EXCEPT ![i] = newLog]
        /\ V1' \in [Servers -> Seq(Terms)]

CopyMaxAndExtend(i) ==
    /\ i \in Servers
    /\ \E j \in Servers :
        /\ IsLongest(j)
        /\ \E suffix \in Seq(Terms) :
            /\ V1' = [V1 EXCEPT ![i] = V1[j] \o suffix]
            /\ V1' \in [Servers -> Seq(Terms)]

CopyMaxAndExtendAxiom(i) ==
    /\ i \in Servers
    /\ \E j \in Servers :
        /\ IsLongest(j)
        /\ \E newLog \in Seq(Terms) :
            /\ IsPrefix(V1[j], newLog)
            /\ V1' = [V1 EXCEPT ![i] = newLog]
            /\ V1' \in [Servers -> Seq(Terms)]

Next ==
    \E i \in Servers :
        \/ Copy(i)
        \/ ExtendAxiom(i)
        \/ CopyMaxAndExtendAxiom(i)

AbsSpec ==
    Init /\ [][Next]_vars

AppendOnlyProp ==
    [] [\A i \in Servers : IsPrefix(V1[i], V1'[i])]_vars

NoConflicts ==
    \A i \in Servers :
        \A j \in Servers :
            IsPrefix(V1[i], V1[j]) \/ IsPrefix(V1[j], V1[i])

EquivExtendProp ==
    [] [\A i \in Servers : Extend(i) <=> ExtendAxiom(i)]_vars

EquivCopyMaxAndExtendProp ==
    [] [\A i \in Servers :
        CopyMaxAndExtend(i) <=> CopyMaxAndExtendAxiom(i)]_vars

O1(S) == Seq(S)
O2 == Init
O3 == Next
O4 == AbsSpec
O5 == AppendOnlyProp
O6 == NoConflicts
O7 == EquivExtendProp
O8 == EquivCopyMaxAndExtendProp

=============================================================================
