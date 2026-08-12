----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

Value == {0, 1}
Process == 1..N
Correct == 1..(N - F)
Faulty == (N - F + 1)..N

Vote == Process \X Value
CorrectVote == Correct \X Value
FaultyVote == Faulty \X Value

Location == {
    "propose",
    "sent0", "sent1",
    "oneStep0", "oneStep1",
    "underlying0", "underlying1"
}

ASSUME /\ N \in Nat
       /\ T \in Nat
       /\ F \in Nat
       /\ N > 3 * T
       /\ F <= T

Senders(votes) ==
    {sender \in Process : \E value \in Value : <<sender, value>> \in votes}

Support(votes, value) ==
    {sender \in Process : <<sender, value>> \in votes}

HeardEnough(votes) ==
    Cardinality(Senders(votes)) >= N - T

HighSupport(votes, value) ==
    2 * Cardinality(Support(votes, value)) > N + 3 * T

LowSupport(votes, value) ==
    2 * Cardinality(Support(votes, value)) > N - T

CanReceive(self, inbox) ==
    /\ self \in Correct
    /\ inbox \in SUBSET (V2 \cup FaultyVote)
    /\ V3[self] \subseteq inbox

Sent(self) ==
    V1[self].location \in {"sent0", "sent1"}

Init ==
    /\ V1 \in [Correct -> [input : Value, location : {"propose"}]]
    /\ V2 = {}
    /\ V3 = [self \in Correct |-> {}]

Receive(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ V3' = [V3 EXCEPT ![self] = inbox]
        /\ UNCHANGED <<V1, V2>>

UponV0(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ V1[self].location = "propose"
        /\ V1[self].input = 0
        /\ V1' = [V1 EXCEPT ![self].location = "sent0"]
        /\ V2' = V2 \cup {<<self, 0>>}
        /\ V3' = [V3 EXCEPT ![self] = inbox]

UponV1(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ V1[self].location = "propose"
        /\ V1[self].input = 1
        /\ V1' = [V1 EXCEPT ![self].location = "sent1"]
        /\ V2' = V2 \cup {<<self, 1>>}
        /\ V3' = [V3 EXCEPT ![self] = inbox]

UponOneStep0(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ Sent(self)
        /\ HeardEnough(inbox)
        /\ HighSupport(inbox, 0)
        /\ V1' = [V1 EXCEPT ![self].location = "oneStep0"]
        /\ V3' = [V3 EXCEPT ![self] = inbox]
        /\ UNCHANGED V2

UponOneStep1(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ Sent(self)
        /\ HeardEnough(inbox)
        /\ HighSupport(inbox, 1)
        /\ V1' = [V1 EXCEPT ![self].location = "oneStep1"]
        /\ V3' = [V3 EXCEPT ![self] = inbox]
        /\ UNCHANGED V2

NoHighSupport(inbox) ==
    /\ ~HighSupport(inbox, 0)
    /\ ~HighSupport(inbox, 1)

UponUnderlying0(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ Sent(self)
        /\ HeardEnough(inbox)
        /\ NoHighSupport(inbox)
        /\ LowSupport(inbox, 0)
        /\ ~LowSupport(inbox, 1)
        /\ V1' = [V1 EXCEPT ![self].location = "underlying0"]
        /\ V3' = [V3 EXCEPT ![self] = inbox]
        /\ UNCHANGED V2

UponUnderlying1(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ Sent(self)
        /\ HeardEnough(inbox)
        /\ NoHighSupport(inbox)
        /\ ~LowSupport(inbox, 0)
        /\ LowSupport(inbox, 1)
        /\ V1' = [V1 EXCEPT ![self].location = "underlying1"]
        /\ V3' = [V3 EXCEPT ![self] = inbox]
        /\ UNCHANGED V2

UponUnderlyingUndecided(self) ==
    \E inbox \in SUBSET (V2 \cup FaultyVote) :
        /\ CanReceive(self, inbox)
        /\ Sent(self)
        /\ HeardEnough(inbox)
        /\ NoHighSupport(inbox)
        /\ LowSupport(inbox, 0)
        /\ LowSupport(inbox, 1)
        /\ V1' = [V1 EXCEPT
                     ![self].location =
                         IF V1[self].input = 0
                         THEN "underlying0"
                         ELSE "underlying1"]
        /\ V3' = [V3 EXCEPT ![self] = inbox]
        /\ UNCHANGED V2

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
    \E self \in Correct : V1[self].location = "oneStep0"

OneStep1 ==
    \E self \in Correct : V1[self].location = "oneStep1"

Underlying0 ==
    \E self \in Correct : V1[self].location = "underlying0"

Underlying1 ==
    \E self \in Correct : V1[self].location = "underlying1"

AllInput0 == \A self \in Correct : V1[self].input = 0
AllInput1 == \A self \in Correct : V1[self].input = 1

Lemma3_0 ==
    AllInput0 => /\ ~OneStep1
                 /\ ~Underlying1

Lemma3_1 ==
    AllInput1 => /\ ~OneStep0
                 /\ ~Underlying0

Lemma4_0 ==
    OneStep0 => /\ ~OneStep1
                /\ ~Underlying1

Lemma4_1 ==
    OneStep1 => /\ ~OneStep0
                /\ ~Underlying0

TypeOK ==
    /\ V1 \in [Correct -> [input : Value, location : Location]]
    /\ V2 \in SUBSET CorrectVote
    /\ \A self \in Correct :
           Cardinality({value \in Value : <<self, value>> \in V2}) <= 1
    /\ V3 \in [Correct -> SUBSET Vote]
    /\ \A self \in Correct : V3[self] \subseteq (V2 \cup FaultyVote)
    /\ \A self \in Correct :
           /\ (V1[self].location = "propose") =>
                  ~\E value \in Value : <<self, value>> \in V2
           /\ (V1[self].location # "propose") =>
                  <<self, V1[self].input>> \in V2

Safety ==
    /\ Lemma3_0
    /\ Lemma3_1
    /\ Lemma4_0
    /\ Lemma4_1

O1 == Value
O2 == Process
O3 == Correct
O4 == Faulty
O5 == Vote
O6 == Location
O7 == vars
O8 == TypeOK
O9 == OneStep0
O10 == OneStep1
O11(self) == Receive(self)
O12 == Init
O13(self) == UponV0(self)
O14(self) == UponV1(self)
O15(self) == UponOneStep0(self)
O16(self) == UponOneStep1(self)
O17(self) == UponUnderlying0(self)
O18(self) == UponUnderlying1(self)
O19(self) == UponUnderlyingUndecided(self)
O20 == Lemma3_0
O21 == Lemma3_1
O22(self) == Step(self)
O23(self) == self \in Correct /\ V1[self].input = 0
O24(self) == self \in Correct /\ V1[self].input = 1

A1(self) == Step(self)

=============================================================================
