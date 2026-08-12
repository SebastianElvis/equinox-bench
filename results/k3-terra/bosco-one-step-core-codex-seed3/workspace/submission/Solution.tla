------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

VARIABLES V1, V2, V3

Vars == <<V1, V2, V3>>

Values == {0, 1}

Processes == 1..N

Correct == 1..(N - F)

Faulty == (N - F + 1)..N

Locations == {"propose", "sent", "decided0", "decided1",
              "underlying0", "underlying1"}

StateType == [pc : Locations, proposal : Values]

VoteSpace == Processes \X Values

CorrectVoteSpace == Correct \X Values

FaultyVotes == Faulty \X Values

ParametersOK ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ F <= T

Location(self) == V1[self].pc

Proposal(self) == V1[self].proposal

MakeState(location, proposal) ==
    [pc |-> location, proposal |-> proposal]

SetLocation(self, location) ==
    [V1 EXCEPT ![self] = MakeState(location, Proposal(self))]

SentVote(self) == <<self, Proposal(self)>>

SentVotesFor(self) == V3 \cap ({self} \X Values)

ValidObservation(self, observation) ==
    /\ self \in Correct
    /\ V2[self] \subseteq observation
    /\ observation \subseteq V3 \cup FaultyVotes

Senders(votes) ==
    {sender \in Processes : \E value \in Values : <<sender, value>> \in votes}

Support(votes, value) ==
    {sender \in Processes : <<sender, value>> \in votes}

HeardEnough(votes) == Cardinality(Senders(votes)) >= N - T

HasOneStepSupport(votes, value) ==
    2 * Cardinality(Support(votes, value)) > N + 3 * T

HasUnderlyingSupport(votes, value) ==
    2 * Cardinality(Support(votes, value)) > N - T

CanDecide(votes, value) ==
    /\ HeardEnough(votes)
    /\ HasOneStepSupport(votes, value)

CanInvokeUnderlying0(votes) ==
    /\ HeardEnough(votes)
    /\ ~HasOneStepSupport(votes, 0)
    /\ ~HasOneStepSupport(votes, 1)
    /\ HasUnderlyingSupport(votes, 0)
    /\ ~HasUnderlyingSupport(votes, 1)

CanInvokeUnderlying1(votes) ==
    /\ HeardEnough(votes)
    /\ ~HasOneStepSupport(votes, 0)
    /\ ~HasOneStepSupport(votes, 1)
    /\ ~HasUnderlyingSupport(votes, 0)
    /\ HasUnderlyingSupport(votes, 1)

CanInvokeUnderlyingUndecided(votes) ==
    /\ HeardEnough(votes)
    /\ ~HasOneStepSupport(votes, 0)
    /\ ~HasOneStepSupport(votes, 1)
    /\ HasUnderlyingSupport(votes, 0)
    /\ HasUnderlyingSupport(votes, 1)

UnderlyingLocation(value) ==
    IF value = 0 THEN "underlying0" ELSE "underlying1"

Init ==
    /\ ParametersOK
    /\ V1 \in [Correct -> StateType]
    /\ \A self \in Correct : Location(self) = "propose"
    /\ V2 = [self \in Correct |-> {}]
    /\ V3 = {}

TypeOK ==
    /\ ParametersOK
    /\ V1 \in [Correct -> StateType]
    /\ V2 \in [Correct -> SUBSET VoteSpace]
    /\ V3 \subseteq CorrectVoteSpace
    /\ \A self \in Correct :
         /\ V2[self] \subseteq V3 \cup FaultyVotes
         /\ IF Location(self) = "propose"
            THEN SentVotesFor(self) = {}
            ELSE SentVotesFor(self) = {SentVote(self)}

Receive(self) ==
    /\ self \in Correct
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ V2' = [V2 EXCEPT ![self] = observation]
         /\ UNCHANGED <<V1, V3>>

UponV0(self) ==
    /\ self \in Correct
    /\ Location(self) = "propose"
    /\ Proposal(self) = 0
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ V1' = SetLocation(self, "sent")
         /\ V2' = [V2 EXCEPT ![self] = observation]
         /\ V3' = V3 \cup {<<self, 0>>}

UponV1(self) ==
    /\ self \in Correct
    /\ Location(self) = "propose"
    /\ Proposal(self) = 1
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ V1' = SetLocation(self, "sent")
         /\ V2' = [V2 EXCEPT ![self] = observation]
         /\ V3' = V3 \cup {<<self, 1>>}

UponOneStep0(self) ==
    /\ self \in Correct
    /\ Location(self) = "sent"
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ CanDecide(observation, 0)
         /\ ~HasOneStepSupport(observation, 1)
         /\ V1' = SetLocation(self, "decided0")
         /\ V2' = [V2 EXCEPT ![self] = observation]
         /\ UNCHANGED V3

UponOneStep1(self) ==
    /\ self \in Correct
    /\ Location(self) = "sent"
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ CanDecide(observation, 1)
         /\ ~HasOneStepSupport(observation, 0)
         /\ V1' = SetLocation(self, "decided1")
         /\ V2' = [V2 EXCEPT ![self] = observation]
         /\ UNCHANGED V3

UponUnderlying0(self) ==
    /\ self \in Correct
    /\ Location(self) = "sent"
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ CanInvokeUnderlying0(observation)
         /\ V1' = SetLocation(self, "underlying0")
         /\ V2' = [V2 EXCEPT ![self] = observation]
         /\ UNCHANGED V3

UponUnderlying1(self) ==
    /\ self \in Correct
    /\ Location(self) = "sent"
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ CanInvokeUnderlying1(observation)
         /\ V1' = SetLocation(self, "underlying1")
         /\ V2' = [V2 EXCEPT ![self] = observation]
         /\ UNCHANGED V3

UponUnderlyingUndecided(self) ==
    /\ self \in Correct
    /\ Location(self) = "sent"
    /\ \E observation \in SUBSET (V3 \cup FaultyVotes) :
         /\ ValidObservation(self, observation)
         /\ CanInvokeUnderlyingUndecided(observation)
         /\ V1' = SetLocation(self, UnderlyingLocation(Proposal(self)))
         /\ V2' = [V2 EXCEPT ![self] = observation]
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

Spec == Init /\ [][Next]_Vars

OneStep0 == \E self \in Correct : Location(self) = "decided0"

OneStep1 == \E self \in Correct : Location(self) = "decided1"

Underlying0 == \E self \in Correct : Location(self) = "underlying0"

Underlying1 == \E self \in Correct : Location(self) = "underlying1"

Agreement == ~(OneStep0 /\ OneStep1)

Lemma3_0 == OneStep0 => ~Underlying1

Lemma3_1 == OneStep1 => ~Underlying0

AllProposals0 == \A self \in Correct : Proposal(self) = 0

AllProposals1 == \A self \in Correct : Proposal(self) = 1

Lemma4_0 == AllProposals0 => /\ ~OneStep1 /\ ~Underlying1

Lemma4_1 == AllProposals1 => /\ ~OneStep0 /\ ~Underlying0

A1(self) == Step(self)

O1 == TypeOK

O2 == OneStep0

O3 == OneStep1

O4 == Lemma3_0

O5 == Lemma3_1

O6 == Lemma4_0

O7 == Lemma4_1

O8 == Agreement

O9 == ParametersOK

O10 == TypeOK

O11(self) == Receive(self)

O12 == Agreement

O13(self) == UponV0(self)

O14(self) == UponV1(self)

O15(self) == UponOneStep0(self)

O16(self) == UponOneStep1(self)

O17(self) == UponUnderlying0(self)

O18(self) == UponUnderlying1(self)

O19(self) == UponUnderlyingUndecided(self)

O20 == OneStep0

O21 == OneStep1

O22(self) == Step(self)

O23(self) == Step(self)

O24(self) == Receive(self)

=============================================================================
