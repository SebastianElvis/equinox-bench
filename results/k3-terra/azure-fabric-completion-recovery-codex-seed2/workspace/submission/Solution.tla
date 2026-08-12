------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

vars == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

Connecting   == "Connecting"
Handshaking  == "Handshaking"
Established  == "Established"
TearingDown  == "TearingDown"
Down         == "Down"

Unused       == "Unused"
Issued       == "Issued"
Completed    == "Completed"
Failed       == "Failed"

NoKind       == "None"
Zc           == "Zc"
NonZc        == "NonZc"

ConnectionStates == {Connecting, Handshaking, Established, TearingDown, Down}
RequestStates    == {Unused, Issued, Completed, Failed}
KindStates       == {NoKind, Zc, NonZc}
IssueKinds       == {Zc, NonZc}

LateRecord(i, g) == [id |-> i, generation |-> g]
LateRecords ==
  {LateRecord(i, g) : i \in Ids, g \in 0..MaxOps}

Outstanding == {i \in Ids : V11[i] = Issued}

LateZcFailure(i) ==
  /\ V7[i] = Zc
  /\ V3[i] = 1
  /\ V9[i]

Init ==
  /\ V2 = Connecting
  /\ V11 = [i \in Ids |-> Unused]
  /\ V7 = [i \in Ids |-> NoKind]
  /\ V3 = [i \in Ids |-> 0]
  /\ V9 = [i \in Ids |-> FALSE]
  /\ V1 = [i \in Ids |-> FALSE]
  /\ V5 = 0
  /\ V4 = [i \in Ids |-> 0]
  /\ V6 = 0
  /\ V10 = 0
  /\ V8 = {}

\* Advance one connection setup phase.
A2 ==
  /\ V2 \in {Connecting, Handshaking}
  /\ V2' = IF V2 = Connecting THEN Handshaking ELSE Established
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Start connection teardown.
A1 ==
  /\ V2 = Established
  /\ V2' = TearingDown
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Finish teardown after all live registry entries leave.
A8 ==
  /\ V2 = TearingDown
  /\ Outstanding = {}
  /\ V5 = 0
  /\ V2' = Down
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Start a new connection. Late notifications stay recorded.
A10 ==
  /\ V2 = Down
  /\ V2' = Connecting
  /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Issue one request and reserve one registry and ring entry.
A9(i, k) ==
  /\ i \in Ids
  /\ k \in IssueKinds
  /\ V2 = Established
  /\ V11[i] = Unused
  /\ V5 < MaxInflight
  /\ V10 < MaxInflight
  /\ V6 < MaxOps
  /\ V11' = [V11 EXCEPT ![i] = Issued]
  /\ V7' = [V7 EXCEPT ![i] = k]
  /\ V3' = [V3 EXCEPT ![i] = 0]
  /\ V9' = [V9 EXCEPT ![i] = FALSE]
  /\ V1' = [V1 EXCEPT ![i] = TRUE]
  /\ V5' = V5 + 1
  /\ UNCHANGED V4
  /\ V6' = V6 + 1
  /\ V10' = V10 + 1
  /\ UNCHANGED V8
  /\ UNCHANGED V2

\* Deliver the result of a zero-copy send.
A4(i) ==
  /\ i \in Ids
  /\ V11[i] = Issued
  /\ V7[i] = Zc
  /\ V3[i] = 0
  /\ ~V9[i]
  /\ V1[i]
  /\ V3' = [V3 EXCEPT ![i] = 1]
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

\* Deliver the zero-copy notification and release its buffer.
A6(i) ==
  /\ i \in Ids
  /\ V11[i] = Issued
  /\ V7[i] = Zc
  /\ V3[i] = 1
  /\ V9[i]
  /\ V1[i]
  /\ V5 > 0
  /\ V10 > 0
  /\ V11' = [V11 EXCEPT ![i] = Completed]
  /\ V3' = [V3 EXCEPT ![i] = 2]
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ V5' = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

\* Deliver and finish one ordinary send.
A3(i) ==
  /\ i \in Ids
  /\ V11[i] = Issued
  /\ V7[i] = NonZc
  /\ V3[i] = 0
  /\ ~V9[i]
  /\ V1[i]
  /\ V5 > 0
  /\ V10 > 0
  /\ V11' = [V11 EXCEPT ![i] = Completed]
  /\ V3' = [V3 EXCEPT ![i] = 1]
  /\ V9' = [V9 EXCEPT ![i] = TRUE]
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ V5' = V5 - 1
  /\ V10' = V10 - 1
  /\ UNCHANGED <<V2, V7, V4, V6, V8>>

\* Fail one live request while teardown is active.
A7(i) ==
  /\ i \in Ids
  /\ V2 = TearingDown
  /\ V11[i] = Issued
  /\ V1[i]
  /\ V5 > 0
  /\ V10 > 0
  /\ V11' = [V11 EXCEPT ![i] = Failed]
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ V5' = V5 - 1
  /\ V10' = IF LateZcFailure(i) THEN V10 ELSE V10 - 1
  /\ V8' = IF LateZcFailure(i)
              THEN V8 \cup {LateRecord(i, V4[i])}
              ELSE V8
  /\ UNCHANGED <<V2, V7, V3, V9, V4, V6>>

\* Consume one late zero-copy notification.
A5(lc) ==
  /\ lc \in V8
  /\ V10 > 0
  /\ V10' = V10 - 1
  /\ V8' = V8 \ {lc}
  /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

\* Recycle one terminal slot. The old notification record stays valid.
A11(i) ==
  /\ i \in Ids
  /\ V11[i] \in {Completed, Failed}
  /\ V11' = [V11 EXCEPT ![i] = Unused]
  /\ V7' = [V7 EXCEPT ![i] = NoKind]
  /\ V3' = [V3 EXCEPT ![i] = 0]
  /\ V9' = [V9 EXCEPT ![i] = FALSE]
  /\ V1' = [V1 EXCEPT ![i] = FALSE]
  /\ V4' = [V4 EXCEPT ![i] = V4[i] + 1]
  /\ UNCHANGED <<V2, V5, V6, V10, V8>>

Next ==
  \/ A2
  \/ A1
  \/ A8
  \/ A10
  \/ \E i \in Ids, k \in IssueKinds : A9(i, k)
  \/ \E i \in Ids : A4(i)
  \/ \E i \in Ids : A6(i)
  \/ \E i \in Ids : A3(i)
  \/ \E i \in Ids : A7(i)
  \/ \E lc \in V8 : A5(lc)
  \/ \E i \in Ids : A11(i)

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ \A i \in Ids :
       /\ WF_vars(A4(i))
       /\ WF_vars(A6(i))
       /\ WF_vars(A3(i))

\* O1 keeps the registry count equal to the live slot count.
O1 ==
  /\ V5 = Cardinality(Outstanding)
  /\ V5 <= MaxInflight

\* O2 bounds the total number of issues.
O2 == V6 <= MaxOps

\* O3 requires each issued slot to become terminal.
O3 ==
  \A i \in Ids :
    []((V11[i] = Issued) => <>(V11[i] = Completed \/ V11[i] = Failed))

\* O4 ties each delivered reply to a result completion.
O4 ==
  \A i \in Ids : V9[i] = (V3[i] > 0)

\* O5 bounds the submitted ring count.
O5 == V10 <= MaxInflight

\* O6 prevents a late record from naming a live slot generation.
O6 ==
  \A i \in Ids :
    (V11[i] = Issued) => (LateRecord(i, V4[i]) \notin V8)

\* O7 gives the two possible completed-slot shapes.
O7 ==
  \A i \in Ids :
    (V11[i] = Completed) =>
      \/ /\ V7[i] = NonZc
         /\ V3[i] = 1
         /\ V9[i]
         /\ ~V1[i]
      \/ /\ V7[i] = Zc
         /\ V3[i] = 2
         /\ V9[i]
         /\ ~V1[i]

\* O8 keeps a buffer pinned exactly while its slot is live.
O8 ==
  \A i \in Ids : V1[i] = (V11[i] = Issued)

\* O9 gives the possible failed-slot shapes.
O9 ==
  \A i \in Ids :
    (V11[i] = Failed) =>
      /\ ~V1[i]
      /\ V7[i] \in IssueKinds
      /\ IF V7[i] = NonZc
            THEN /\ V3[i] = 0
                 /\ ~V9[i]
            ELSE V3[i] \in 0..1

\* O10 accounts for ring entries that wait for late notifications.
O10 == V10 = V5 + Cardinality(V8)

\* O11 gives the two possible live zero-copy stages.
O11 ==
  \A i \in Ids :
    (V11[i] = Issued /\ V7[i] = Zc) =>
      \/ /\ V3[i] = 0
         /\ ~V9[i]
         /\ V1[i]
      \/ /\ V3[i] = 1
         /\ V9[i]
         /\ V1[i]

\* O13 gives the reset shape of an unused slot.
O13 ==
  \A i \in Ids :
    (V11[i] = Unused) =>
      /\ V7[i] = NoKind
      /\ V3[i] = 0
      /\ ~V9[i]
      /\ ~V1[i]

\* O14 permits a matching late record only for a failed old slot.
O14 ==
  \A i \in Ids :
    (LateRecord(i, V4[i]) \in V8) => (V11[i] = Failed)

\* O15 checks all state domains.
O15 ==
  /\ V2 \in ConnectionStates
  /\ V11 \in [Ids -> RequestStates]
  /\ V7 \in [Ids -> KindStates]
  /\ V3 \in [Ids -> 0..2]
  /\ V9 \in [Ids -> BOOLEAN]
  /\ V1 \in [Ids -> BOOLEAN]
  /\ V5 \in 0..MaxInflight
  /\ V4 \in [Ids -> 0..MaxOps]
  /\ V6 \in 0..MaxOps
  /\ V10 \in 0..MaxInflight
  /\ V8 \subseteq LateRecords

\* O12 is the main safety contract.
O12 ==
  /\ O1
  /\ O2
  /\ O4
  /\ O5
  /\ O6
  /\ O7
  /\ O8
  /\ O9
  /\ O10
  /\ O11
  /\ O13
  /\ O14
  /\ O15

=============================================================================
