---------------- MODULE Solution ----------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Servers, Terms, StartTerm, NodeOne, NodeTwo, NodeThree

VARIABLE V1

ASSUME
    /\ IsFiniteSet(Servers)
    /\ StartTerm \in Terms

vars == <<V1>>

\* These operators give TLC a finite instance for Solution.cfg.
MCServers == {NodeOne, NodeTwo, NodeThree}

MCTerms == 0..1

MCStartTerm == 0

MCSeq(S) ==
    UNION {[1..n -> S] : n \in 0..5}

MCTypeOK ==
    V1 \in [MCServers -> MCSeq(MCTerms)]

InitialLogs ==
    {log \in Seq({StartTerm}) : Len(log) \in {0, 2, 4}}

TypeOK ==
    V1 \in [Servers -> Seq(Terms)]

Init ==
    V1 \in [Servers -> InitialLogs]

Copy(i) ==
    /\ TypeOK
    /\ \E j \in Servers:
        /\ Len(V1[i]) < Len(V1[j])
        /\ \E copied \in Seq(Terms):
            /\ copied # <<>>
            /\ \E remaining \in Seq(Terms):
                /\ V1[j] = V1[i] \o copied \o remaining
                /\ V1' = [V1 EXCEPT ![i] = V1[i] \o copied]
                /\ V1' \in [Servers -> Seq(Terms)]

Extend(i) ==
    /\ TypeOK
    /\ \A j \in Servers: Len(V1[j]) <= Len(V1[i])
    /\ \E suffix \in Seq(Terms):
        /\ V1' = [V1 EXCEPT ![i] = V1[i] \o suffix]
        /\ V1' \in [Servers -> Seq(Terms)]

ExtendAxiom(i) ==
    /\ TypeOK
    /\ \A j \in Servers: Len(V1[j]) <= Len(V1[i])
    /\ \E nextLog \in Seq(Terms):
        /\ V1' = [V1 EXCEPT ![i] = nextLog]
        /\ V1' \in [Servers -> Seq(Terms)]
        /\ \E suffix \in Seq(Terms): nextLog = V1[i] \o suffix

CopyMaxAndExtend(i) ==
    /\ TypeOK
    /\ \E j \in Servers:
        /\ \A k \in Servers: Len(V1[k]) <= Len(V1[j])
        /\ \E suffix \in Seq(Terms):
            /\ V1' = [V1 EXCEPT ![i] = V1[j] \o suffix]
            /\ V1' \in [Servers -> Seq(Terms)]

CopyMaxAndExtendAxiom(i) ==
    /\ TypeOK
    /\ \E nextLog \in Seq(Terms):
        /\ V1' = [V1 EXCEPT ![i] = nextLog]
        /\ V1' \in [Servers -> Seq(Terms)]
        /\ \E j \in Servers:
            /\ \A k \in Servers: Len(V1[k]) <= Len(V1[j])
            /\ \E suffix \in Seq(Terms): nextLog = V1[j] \o suffix

Next ==
    \E i \in Servers:
        \/ Copy(i)
        \/ ExtendAxiom(i)
        \/ CopyMaxAndExtendAxiom(i)

AbsSpec ==
    Init /\ [][Next]_vars

AppendOnlyProp ==
    [] [\A i \in Servers:
            \E suffix \in Seq(Terms): V1'[i] = V1[i] \o suffix]_vars

NoConflicts ==
    \A i, j \in Servers:
        \/ \E suffix \in Seq(Terms): V1[j] = V1[i] \o suffix
        \/ \E suffix \in Seq(Terms): V1[i] = V1[j] \o suffix

EquivExtendProp ==
    [] [\A i \in Servers: Extend(i) <=> ExtendAxiom(i)]_vars

EquivCopyMaxAndExtendProp ==
    [] [\A i \in Servers:
            CopyMaxAndExtend(i) <=> CopyMaxAndExtendAxiom(i)]_vars

=============================================================================
