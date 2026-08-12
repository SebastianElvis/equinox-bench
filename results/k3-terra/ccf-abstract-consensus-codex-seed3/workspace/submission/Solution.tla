---------------- MODULE Solution ----------------
EXTENDS Naturals, Sequences

CONSTANTS NodeOne, NodeTwo, NodeThree, Servers, Terms, StartTerm

VARIABLE V1

ASSUME StartTerm \in Terms

\* A finite model for the supplied TLC configuration.
MCServers == {NodeOne, NodeTwo, NodeThree}
MCTerms == 0..2
MCStartTerm == 0

MCSeq(S) ==
    {<<>>}
    \cup {<<a>> : a \in S}
    \cup {<<a, b>> : a \in S, b \in S}
    \cup {<<a, b, c>> : a \in S, b \in S, c \in S}
    \cup {<<a, b, c, d>> : a \in S, b \in S, c \in S, d \in S}
    \cup {<<a, b, c, d, e>> : a \in S, b \in S, c \in S, d \in S, e \in S}

MCTypeOK == V1 \in [MCServers -> MCSeq(MCTerms)]

Prefix(s, t) ==
    /\ Len(s) \leq Len(t)
    /\ \A k \in 1..Len(s) : s[k] = t[k]

InitialLogs ==
    {log \in Seq(Terms) :
        /\ Len(log) \in {0, 2, 4}
        /\ \A k \in DOMAIN log : log[k] = StartTerm}

TypeOK == V1 \in [Servers -> Seq(Terms)]

Init ==
    /\ V1 \in [Servers -> InitialLogs]
    /\ TypeOK

Copy(i) ==
    /\ TypeOK
    /\ i \in Servers
    /\ \E j \in Servers :
        /\ Len(V1[i]) < Len(V1[j])
        /\ Prefix(V1[i], V1[j])
        /\ \E n \in ((Len(V1[i]) + 1)..Len(V1[j])) :
            /\ V1' = [V1 EXCEPT ![i] = SubSeq(V1[j], 1, n)]
            /\ V1' \in [Servers -> Seq(Terms)]

Extend(i) ==
    /\ TypeOK
    /\ i \in Servers
    /\ \A j \in Servers : Len(V1[j]) \leq Len(V1[i])
    /\ \E suffix \in Seq(Terms) :
        /\ V1[i] \o suffix \in Seq(Terms)
        /\ V1' = [V1 EXCEPT ![i] = V1[i] \o suffix]
        /\ V1' \in [Servers -> Seq(Terms)]

ExtendAxiom(i) ==
    /\ TypeOK
    /\ i \in Servers
    /\ \A j \in Servers : Len(V1[j]) \leq Len(V1[i])
    /\ \E newLog \in Seq(Terms) :
        /\ Prefix(V1[i], newLog)
        /\ V1' = [V1 EXCEPT ![i] = newLog]

CopyMaxAndExtend(i) ==
    /\ TypeOK
    /\ i \in Servers
    /\ \E j \in Servers :
        /\ \A k \in Servers : Len(V1[k]) \leq Len(V1[j])
        /\ \E suffix \in Seq(Terms) :
            /\ V1[j] \o suffix \in Seq(Terms)
            /\ V1' = [V1 EXCEPT ![i] = V1[j] \o suffix]
            /\ V1' \in [Servers -> Seq(Terms)]

CopyMaxAndExtendAxiom(i) ==
    /\ TypeOK
    /\ i \in Servers
    /\ \E j \in Servers :
        /\ \A k \in Servers : Len(V1[k]) \leq Len(V1[j])
        /\ \E newLog \in Seq(Terms) :
            /\ Prefix(V1[j], newLog)
            /\ V1' = [V1 EXCEPT ![i] = newLog]

Next ==
    \E i \in Servers :
        \/ Copy(i)
        \/ ExtendAxiom(i)
        \/ CopyMaxAndExtendAxiom(i)

AbsSpec == Init /\ [][Next]_V1

AppendOnlyProp ==
    \A i \in Servers : Prefix(V1[i], V1'[i])

NoConflicts ==
    \A i \in Servers :
        \A j \in Servers :
            Prefix(V1[i], V1[j]) \/ Prefix(V1[j], V1[i])

EquivExtendProp ==
    \A i \in Servers : Extend(i) <=> ExtendAxiom(i)

EquivCopyMaxAndExtendProp ==
    \A i \in Servers :
        CopyMaxAndExtend(i) <=> CopyMaxAndExtendAxiom(i)

=================================================
