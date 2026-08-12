----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

ASSUME N \in Nat
       /\ T \in Nat
       /\ F \in Nat
       /\ N > 3 * T
       /\ F <= T

Values  == {0, 1}
NoValue == 2
Proc    == 1..N
Correct == 1..(N - F)
Faulty  == (N - F + 1)..N

Votes        == [sender : Proc, value : Values]
FaultyVotes  == [sender : Faulty, value : Values]
CorrectVotes == [sender : Correct, value : Values]

ProposalState(v) ==
    [proposal |-> v, phase |-> "propose", value |-> NoValue]

SentState(v) ==
    [proposal |-> v, phase |-> "sent", value |-> NoValue]

OneStepState(proposal, v) ==
    [proposal |-> proposal, phase |-> "one-step", value |-> v]

UnderlyingState(proposal, v) ==
    [proposal |-> proposal, phase |-> "underlying", value |-> v]

ControlStates ==
    {ProposalState(v) : v \in Values}
    \cup {SentState(v) : v \in Values}
    \cup {OneStepState(p, v) : p \in Values, v \in Values}
    \cup {UnderlyingState(p, v) : p \in Values, v \in Values}

Vote(sender, value) == [sender |-> sender, value |-> value]

SentVote(self) == Vote(self, V1[self].proposal)

ObservedSenders(received) ==
    {sender \in Proc : \E value \in Values : Vote(sender, value) \in received}

Support(received, value) ==
    Cardinality({sender \in Proc : Vote(sender, value) \in received})

HeardEnough(received) == Cardinality(ObservedSenders(received)) >= N - T

High(received, value) == 2 * Support(received, value) > N + 3 * T

Low(received, value) == 2 * Support(received, value) > N - T

CanReceive(self, received) ==
    /\ self \in Correct
    /\ received \in SUBSET (V3 \cup FaultyVotes)
    /\ V2[self] \subseteq received

Init ==
    /\ V1 \in [Correct -> {ProposalState(0), ProposalState(1)}]
    /\ V2 = [self \in Correct |-> {}]
    /\ V3 = {}

Receive(self) ==
    /\ self \in Correct
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ V2' = [V2 EXCEPT ![self] = received]
    /\ UNCHANGED <<V1, V3>>

UponV0(self) ==
    /\ self \in Correct
    /\ V1[self] = ProposalState(0)
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ V1' = [V1 EXCEPT ![self] = SentState(0)]
          /\ V2' = [V2 EXCEPT ![self] = received]
          /\ V3' = V3 \cup {Vote(self, 0)}

UponV1(self) ==
    /\ self \in Correct
    /\ V1[self] = ProposalState(1)
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ V1' = [V1 EXCEPT ![self] = SentState(1)]
          /\ V2' = [V2 EXCEPT ![self] = received]
          /\ V3' = V3 \cup {Vote(self, 1)}

UponOneStep0(self) ==
    /\ self \in Correct
    /\ V1[self].phase = "sent"
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ HeardEnough(received)
          /\ High(received, 0)
          /\ V1' = [V1 EXCEPT
                       ![self] = OneStepState(V1[self].proposal, 0)]
          /\ V2' = [V2 EXCEPT ![self] = received]
    /\ UNCHANGED V3

UponOneStep1(self) ==
    /\ self \in Correct
    /\ V1[self].phase = "sent"
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ HeardEnough(received)
          /\ High(received, 1)
          /\ V1' = [V1 EXCEPT
                       ![self] = OneStepState(V1[self].proposal, 1)]
          /\ V2' = [V2 EXCEPT ![self] = received]
    /\ UNCHANGED V3

UponUnderlying0(self) ==
    /\ self \in Correct
    /\ V1[self].phase = "sent"
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ HeardEnough(received)
          /\ ~High(received, 0)
          /\ ~High(received, 1)
          /\ Low(received, 0)
          /\ ~Low(received, 1)
          /\ V1' = [V1 EXCEPT
                       ![self] = UnderlyingState(V1[self].proposal, 0)]
          /\ V2' = [V2 EXCEPT ![self] = received]
    /\ UNCHANGED V3

UponUnderlying1(self) ==
    /\ self \in Correct
    /\ V1[self].phase = "sent"
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ HeardEnough(received)
          /\ ~High(received, 0)
          /\ ~High(received, 1)
          /\ ~Low(received, 0)
          /\ Low(received, 1)
          /\ V1' = [V1 EXCEPT
                       ![self] = UnderlyingState(V1[self].proposal, 1)]
          /\ V2' = [V2 EXCEPT ![self] = received]
    /\ UNCHANGED V3

UponUnderlyingUndecided(self) ==
    /\ self \in Correct
    /\ V1[self].phase = "sent"
    /\ \E received \in SUBSET (V3 \cup FaultyVotes) :
          /\ V2[self] \subseteq received
          /\ HeardEnough(received)
          /\ ~High(received, 0)
          /\ ~High(received, 1)
          /\ Low(received, 0)
          /\ Low(received, 1)
          /\ V1' = [V1 EXCEPT
                       ![self] = UnderlyingState(V1[self].proposal,
                                                  V1[self].proposal)]
          /\ V2' = [V2 EXCEPT ![self] = received]
    /\ UNCHANGED V3

Step(self) ==
    \/ Receive(self)
    \/ UponV0(self)
    \/ UponV1(self)
    \/ UponOneStep0(self)
    \/ UponOneStep1(self)
    \/ UponUnderlying0(self)
    \/ UponUnderlying1(self)
    \/ UponUnderlyingUndecided(self)

Next == \E self \in Correct : Step(self)

Spec == Init /\ [][Next]_vars

OneStep0 ==
    \E self \in Correct :
        /\ V1[self].phase = "one-step"
        /\ V1[self].value = 0

OneStep1 ==
    \E self \in Correct :
        /\ V1[self].phase = "one-step"
        /\ V1[self].value = 1

Underlying0 ==
    \E self \in Correct :
        /\ V1[self].phase = "underlying"
        /\ V1[self].value = 0

Underlying1 ==
    \E self \in Correct :
        /\ V1[self].phase = "underlying"
        /\ V1[self].value = 1

Lemma3_0 == OneStep0 => ~OneStep1 /\ ~Underlying1

Lemma3_1 == OneStep1 => ~OneStep0 /\ ~Underlying0

AllPropose(value) ==
    \A self \in Correct : V1[self].proposal = value

Lemma4_0 ==
    AllPropose(0) =>
        \A self \in Correct :
            ~(/\ V1[self].phase \in {"one-step", "underlying"}
              /\ V1[self].value = 1)

Lemma4_1 ==
    AllPropose(1) =>
        \A self \in Correct :
            ~(/\ V1[self].phase \in {"one-step", "underlying"}
              /\ V1[self].value = 0)

TypeOK ==
    /\ V1 \in [Correct -> ControlStates]
    /\ V2 \in [Correct -> SUBSET Votes]
    /\ V3 \in SUBSET CorrectVotes
    /\ \A self \in Correct :
          /\ V2[self] \subseteq V3 \cup FaultyVotes
          /\ (SentVote(self) \in V3) <=> V1[self].phase # "propose"
    /\ \A self \in Correct :
          ~(/\ Vote(self, 0) \in V3
            /\ Vote(self, 1) \in V3)

\* The YAML interface uses opaque names. These aliases keep that interface
\* executable while the semantic names above remain available.
O1  == Values
O2  == Proc
O3  == Correct
O4  == Faulty
O5  == Votes
O6  == TypeOK
O7  == Lemma3_0
O8  == Lemma3_1
O9  == Lemma4_0
O10 == Lemma4_1
O11(self) == Receive(self)
O12 == OneStep0
O13(self) == UponV0(self)
O14(self) == UponV1(self)
O15(self) == UponOneStep0(self)
O16(self) == UponOneStep1(self)
O17(self) == UponUnderlying0(self)
O18(self) == UponUnderlying1(self)
O19(self) == UponUnderlyingUndecided(self)
O20 == OneStep1
O21 == vars
O22(self) == Support(V2[self], 0)
O23(self) == Support(V2[self], 1)
O24(self) == Step(self)
A1(self) == Step(self)

=============================================================================
