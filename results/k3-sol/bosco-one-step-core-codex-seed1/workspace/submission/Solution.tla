------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME /\ N \in Nat
       /\ T \in Nat
       /\ F \in Nat
       /\ N > 3 * T
       /\ F <= T

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

Value == {0, 1}
Process == 1..N
Correct == 1..(N - F)
Faulty == (N - F + 1)..N

Pc == {"propose", "sent", "one-step-0", "one-step-1",
       "underlying-0", "underlying-1"}
LocalState == [proposal : Value, pc : Pc]

AllVotes == Process \X Value
FaultyVotes == Faulty \X Value

Senders(votes) ==
    {sender \in Process : \E value \in Value : <<sender, value>> \in votes}

Support(votes, value) ==
    {sender \in Process : <<sender, value>> \in votes}

HeardEnough(votes) == Cardinality(Senders(votes)) >= N - T

High(votes, value) ==
    2 * Cardinality(Support(votes, value)) > N + 3 * T

Low(votes, value) ==
    2 * Cardinality(Support(votes, value)) > N - T

CanOneStep(votes, value) ==
    /\ HeardEnough(votes)
    /\ High(votes, value)

CanUseOnly(votes, value) ==
    /\ HeardEnough(votes)
    /\ Low(votes, value)
    /\ ~Low(votes, 1 - value)
    /\ ~High(votes, 0)
    /\ ~High(votes, 1)

CanUseProposal(votes) ==
    /\ HeardEnough(votes)
    /\ Low(votes, 0)
    /\ Low(votes, 1)
    /\ ~High(votes, 0)
    /\ ~High(votes, 1)

ReceiveChoices(self) ==
    {received \in SUBSET (V3 \cup FaultyVotes) :
        V2[self] \subseteq received}

SetPc(self, newPc) ==
    [V1 EXCEPT ![self] =
        [proposal |-> V1[self].proposal, pc |-> newPc]]

SetReceived(self, received) == [V2 EXCEPT ![self] = received]

ObserveOnly(self, received) ==
    /\ V1' = V1
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3

Broadcast0AfterReceive(self, received) ==
    /\ V1[self].pc = "propose"
    /\ V1[self].proposal = 0
    /\ V1' = SetPc(self, "sent")
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3 \cup {<<self, 0>>}

Broadcast1AfterReceive(self, received) ==
    /\ V1[self].pc = "propose"
    /\ V1[self].proposal = 1
    /\ V1' = SetPc(self, "sent")
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3 \cup {<<self, 1>>}

OneStep0AfterReceive(self, received) ==
    /\ V1[self].pc = "sent"
    /\ CanOneStep(received, 0)
    /\ V1' = SetPc(self, "one-step-0")
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3

OneStep1AfterReceive(self, received) ==
    /\ V1[self].pc = "sent"
    /\ CanOneStep(received, 1)
    /\ V1' = SetPc(self, "one-step-1")
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3

Underlying0AfterReceive(self, received) ==
    /\ V1[self].pc = "sent"
    /\ CanUseOnly(received, 0)
    /\ V1' = SetPc(self, "underlying-0")
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3

Underlying1AfterReceive(self, received) ==
    /\ V1[self].pc = "sent"
    /\ CanUseOnly(received, 1)
    /\ V1' = SetPc(self, "underlying-1")
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3

UnderlyingProposalAfterReceive(self, received) ==
    /\ V1[self].pc = "sent"
    /\ CanUseProposal(received)
    /\ V1' = SetPc(self,
                    IF V1[self].proposal = 0
                    THEN "underlying-0"
                    ELSE "underlying-1")
    /\ V2' = SetReceived(self, received)
    /\ V3' = V3

Receive(self) ==
    /\ self \in Correct
    /\ \E received \in ReceiveChoices(self) :
           ObserveOnly(self, received)

UponV0(self) ==
    /\ self \in Correct
    /\ Broadcast0AfterReceive(self, V2[self])

UponV1(self) ==
    /\ self \in Correct
    /\ Broadcast1AfterReceive(self, V2[self])

UponOneStep0(self) ==
    /\ self \in Correct
    /\ OneStep0AfterReceive(self, V2[self])

UponOneStep1(self) ==
    /\ self \in Correct
    /\ OneStep1AfterReceive(self, V2[self])

UponUnderlying0(self) ==
    /\ self \in Correct
    /\ Underlying0AfterReceive(self, V2[self])

UponUnderlying1(self) ==
    /\ self \in Correct
    /\ Underlying1AfterReceive(self, V2[self])

UponUnderlyingUndecided(self) ==
    /\ self \in Correct
    /\ UnderlyingProposalAfterReceive(self, V2[self])

Step(self) ==
    /\ self \in Correct
    /\ \E received \in ReceiveChoices(self) :
           \/ Broadcast0AfterReceive(self, received)
           \/ Broadcast1AfterReceive(self, received)
           \/ OneStep0AfterReceive(self, received)
           \/ OneStep1AfterReceive(self, received)
           \/ Underlying0AfterReceive(self, received)
           \/ Underlying1AfterReceive(self, received)
           \/ UnderlyingProposalAfterReceive(self, received)
           \/ ObserveOnly(self, received)

Init ==
    /\ \E input \in [Correct -> Value] :
           V1 = [self \in Correct |->
                    [proposal |-> input[self], pc |-> "propose"]]
    /\ V2 = [self \in Correct |-> {}]
    /\ V3 = {}

Next == \E self \in Correct : Step(self)

Spec == Init /\ [][Next]_vars

TypeOK ==
    /\ V1 \in [Correct -> LocalState]
    /\ V2 \in [Correct -> SUBSET AllVotes]
    /\ V3 \subseteq (Correct \X Value)
    /\ \A self \in Correct :
           /\ V2[self] \subseteq (V3 \cup FaultyVotes)
           /\ (V1[self].pc = "propose")
                <=> (<<self, V1[self].proposal>> \notin V3)
           /\ \A value \in Value :
                  <<self, value>> \in V3
                    => value = V1[self].proposal

OneStep0 ==
    \E self \in Correct : V1[self].pc = "one-step-0"

OneStep1 ==
    \E self \in Correct : V1[self].pc = "one-step-1"

Underlying0 ==
    \E self \in Correct : V1[self].pc = "underlying-0"

Underlying1 ==
    \E self \in Correct : V1[self].pc = "underlying-1"

AllInput0 == \A self \in Correct : V1[self].proposal = 0
AllInput1 == \A self \in Correct : V1[self].proposal = 1

Lemma3_0 == OneStep0 => /\ ~OneStep1
                         /\ ~Underlying1

Lemma3_1 == OneStep1 => /\ ~OneStep0
                         /\ ~Underlying0

Lemma4_0 == AllInput0 => /\ ~OneStep1
                         /\ ~Underlying1

Lemma4_1 == AllInput1 => /\ ~OneStep0
                         /\ ~Underlying0

Agreement == ~(OneStep0 /\ OneStep1)

Safety == /\ Agreement
          /\ Lemma3_0
          /\ Lemma3_1
          /\ Lemma4_0
          /\ Lemma4_1

\* The aliases implement the names in task/interface.yaml.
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
O16 == Safety
O17(self) == UponOneStep1(self)
O18(self) == UponUnderlying0(self)
O19(self) == UponUnderlying1(self)
O20 == AllInput0
O21 == AllInput1
O22(self) == UponUnderlyingUndecided(self)
O23(self) == /\ self \in Correct
             /\ CanOneStep(V2[self], 0)
O24(self) == /\ self \in Correct
             /\ CanOneStep(V2[self], 1)
A1(self) == Step(self)

=============================================================================
