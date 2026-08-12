----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

Value == {0, 1}

Proc == 1..N
Correct == 1..(N - F)
Faulty == (N - F + 1)..N

Votes == Proc \X Value
CorrectVotes == { vote \in Votes : vote[1] \in Correct }
FaultyVotes == { vote \in Votes : vote[1] \in Faulty }

PC == {"propose", "sent", "decided0", "decided1", "underlying0", "underlying1"}
ProcessState == [pc : PC, proposal : Value]

ModelAssumptions ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ F <= T

VoteCount(value, observed) ==
    Cardinality({ sender \in Proc : <<sender, value>> \in observed })

HeardCount(observed) ==
    Cardinality({ sender \in Proc : \E value \in Value : <<sender, value>> \in observed })

Lower(value, observed) == 2 * VoteCount(value, observed) > N - T

OneStep(value, observed) == 2 * VoteCount(value, observed) > N + 3 * T

CanReceive(self, observed) ==
    /\ observed \subseteq V3 \cup FaultyVotes
    /\ V2[self] \subseteq observed

ReceivedEnough(observed) == HeardCount(observed) >= N - T

NoOneStep(observed) ==
    /\ ~OneStep(0, observed)
    /\ ~OneStep(1, observed)

StateWith(self, pc) ==
    [pc |-> pc, proposal |-> V1[self].proposal]

Init ==
    /\ ModelAssumptions
    /\ V1 \in [Correct -> [pc : {"propose"}, proposal : Value]]
    /\ V2 = [self \in Correct |-> {}]
    /\ V3 = {}

Receive(self) ==
    /\ self \in Correct
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ V1' = V1
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3

UponV0(self) ==
    /\ self \in Correct
    /\ V1[self].pc = "propose"
    /\ V1[self].proposal = 0
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ V1' = [V1 EXCEPT ![self] = StateWith(self, "sent")]
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3 \cup {<<self, 0>>}

UponV1(self) ==
    /\ self \in Correct
    /\ V1[self].pc = "propose"
    /\ V1[self].proposal = 1
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ V1' = [V1 EXCEPT ![self] = StateWith(self, "sent")]
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3 \cup {<<self, 1>>}

UponOneStep0(self) ==
    /\ self \in Correct
    /\ V1[self].pc = "sent"
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ ReceivedEnough(observed)
        /\ OneStep(0, observed)
        /\ V1' = [V1 EXCEPT ![self] = StateWith(self, "decided0")]
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3

UponOneStep1(self) ==
    /\ self \in Correct
    /\ V1[self].pc = "sent"
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ ReceivedEnough(observed)
        /\ OneStep(1, observed)
        /\ V1' = [V1 EXCEPT ![self] = StateWith(self, "decided1")]
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3

UponUnderlying0(self) ==
    /\ self \in Correct
    /\ V1[self].pc = "sent"
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ ReceivedEnough(observed)
        /\ Lower(0, observed)
        /\ ~Lower(1, observed)
        /\ NoOneStep(observed)
        /\ V1' = [V1 EXCEPT ![self] = StateWith(self, "underlying0")]
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3

UponUnderlying1(self) ==
    /\ self \in Correct
    /\ V1[self].pc = "sent"
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ ReceivedEnough(observed)
        /\ ~Lower(0, observed)
        /\ Lower(1, observed)
        /\ NoOneStep(observed)
        /\ V1' = [V1 EXCEPT ![self] = StateWith(self, "underlying1")]
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3

UponUnderlyingUndecided(self) ==
    /\ self \in Correct
    /\ V1[self].pc = "sent"
    /\ \E observed \in SUBSET (V3 \cup FaultyVotes) :
        /\ CanReceive(self, observed)
        /\ ReceivedEnough(observed)
        /\ Lower(0, observed)
        /\ Lower(1, observed)
        /\ NoOneStep(observed)
        /\ V1' =
            [V1 EXCEPT ![self] =
                StateWith(self,
                    IF V1[self].proposal = 0 THEN "underlying0" ELSE "underlying1")]
        /\ V2' = [V2 EXCEPT ![self] = observed]
        /\ V3' = V3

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

OneStep0 == \E self \in Correct : V1[self].pc = "decided0"
OneStep1 == \E self \in Correct : V1[self].pc = "decided1"

Underlying0 == \E self \in Correct : V1[self].pc = "underlying0"
Underlying1 == \E self \in Correct : V1[self].pc = "underlying1"

Unanimous0 == \A self \in Correct : V1[self].proposal = 0
Unanimous1 == \A self \in Correct : V1[self].proposal = 1

TypeOK ==
    /\ V1 \in [Correct -> ProcessState]
    /\ V2 \in [Correct -> SUBSET Votes]
    /\ V3 \subseteq CorrectVotes
    /\ \A self \in Correct :
        /\ V2[self] \subseteq V3 \cup FaultyVotes
        /\ \A value \in Value :
            <<self, value>> \in V3 => value = V1[self].proposal
    /\ \A self \in Correct :
        (V1[self].pc # "propose") => <<self, V1[self].proposal>> \in V3

Agreement == ~(OneStep0 /\ OneStep1)

Lemma3_0 == OneStep0 => /\ ~OneStep1 /\ ~Underlying1
Lemma3_1 == OneStep1 => /\ ~OneStep0 /\ ~Underlying0

Lemma4_0 == Unanimous0 => /\ ~OneStep1 /\ ~Underlying1
Lemma4_1 == Unanimous1 => /\ ~OneStep0 /\ ~Underlying0

\* These names support the benchmark interface.
A1(self) == Step(self)
O1 == Init
O2 == Next
O3 == Spec
O4 == TypeOK
O5 == Lemma3_0
O6 == Lemma3_1
O7 == Lemma4_0
O8 == Lemma4_1
O9 == OneStep0
O10 == OneStep1
O11(self) == Receive(self)
O12 == Agreement
O13(self) == UponV0(self)
O14(self) == UponV1(self)
O15(self) == UponOneStep0(self)
O16(self) == UponOneStep1(self)
O17(self) == UponUnderlying0(self)
O18(self) == UponUnderlying1(self)
O19(self) == UponUnderlyingUndecided(self)
O20 == Underlying0
O21 == Underlying1
O22(self) == Step(self)
O23(self) == UponV0(self) \/ UponV1(self)
O24(self) == UponOneStep0(self) \/ UponOneStep1(self)

=============================================================================
