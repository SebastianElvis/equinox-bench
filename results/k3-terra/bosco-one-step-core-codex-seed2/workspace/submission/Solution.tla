----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, T, F

ASSUME /\ N \in Nat
       /\ T \in Nat
       /\ F \in Nat
       /\ N > 3 * T
       /\ F <= T

Values == {0, 1}
Processes == 1..N
Correct == 1..(N - F)
Faulty == (N - F + 1)..N
Votes == Processes \X Values
CorrectVotes == Correct \X Values
FaultyVotes == Faulty \X Values

Propose0 == "propose0"
Propose1 == "propose1"
Sent0 == "sent0"
Sent1 == "sent1"
Decided0 == "decided0"
Decided1 == "decided1"
Underlying0 == "underlying0"
Underlying1 == "underlying1"

Locations == {Propose0, Propose1, Sent0, Sent1,
              Decided0, Decided1, Underlying0, Underlying1}
SentLocations == {Sent0, Sent1}
After0Locations == {Sent0, Decided0, Underlying0}
After1Locations == {Sent1, Decided1, Underlying1}

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

\* V1 is the control location of each correct process.
\* V2 is the set of votes observed by each correct process.
\* V3 is the set of votes sent by correct processes.

Vote(sender, value) == <<sender, value>>

OriginalValue(self) ==
    IF V1[self] \in {Propose0, Sent0, Decided0, Underlying0}
    THEN 0
    ELSE 1

Senders(observations) ==
    {sender \in Processes :
        \E value \in Values : Vote(sender, value) \in observations}

Supporters(observations, value) ==
    {sender \in Processes : Vote(sender, value) \in observations}

HeardEnough(observations) ==
    Cardinality(Senders(observations)) >= N - T

HighSupport(observations, value) ==
    2 * Cardinality(Supporters(observations, value)) > N + 3 * T

LowerSupport(observations, value) ==
    2 * Cardinality(Supporters(observations, value)) > N - T

CanOneStep(observations, value) ==
    /\ HeardEnough(observations)
    /\ HighSupport(observations, value)

NoHighSupport(observations) ==
    /\ ~HighSupport(observations, 0)
    /\ ~HighSupport(observations, 1)

OneStep0 ==
    {self \in Correct : CanOneStep(V2[self], 0)}

OneStep1 ==
    {self \in Correct : CanOneStep(V2[self], 1)}

ObservationMayGrowTo(self, observations) ==
    /\ observations \in SUBSET (V3 \cup FaultyVotes)
    /\ V2[self] \subseteq observations

Receive(self) ==
    /\ self \in Correct
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ V2' = [V2 EXCEPT ![self] = observations]
    /\ UNCHANGED <<V1, V3>>

UponV0(self) ==
    /\ self \in Correct
    /\ V1[self] = Propose0
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ V1' = [V1 EXCEPT ![self] = Sent0]
         /\ V2' = [V2 EXCEPT ![self] = observations]
         /\ V3' = V3 \cup {Vote(self, 0)}

UponV1(self) ==
    /\ self \in Correct
    /\ V1[self] = Propose1
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ V1' = [V1 EXCEPT ![self] = Sent1]
         /\ V2' = [V2 EXCEPT ![self] = observations]
         /\ V3' = V3 \cup {Vote(self, 1)}

UponOneStep0(self) ==
    /\ self \in Correct
    /\ V1[self] \in SentLocations
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ CanOneStep(observations, 0)
         /\ V1' = [V1 EXCEPT ![self] = Decided0]
         /\ V2' = [V2 EXCEPT ![self] = observations]
         /\ UNCHANGED V3

UponOneStep1(self) ==
    /\ self \in Correct
    /\ V1[self] \in SentLocations
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ CanOneStep(observations, 1)
         /\ V1' = [V1 EXCEPT ![self] = Decided1]
         /\ V2' = [V2 EXCEPT ![self] = observations]
         /\ UNCHANGED V3

UponUnderlying0(self) ==
    /\ self \in Correct
    /\ V1[self] \in SentLocations
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ HeardEnough(observations)
         /\ LowerSupport(observations, 0)
         /\ ~LowerSupport(observations, 1)
         /\ NoHighSupport(observations)
         /\ V1' = [V1 EXCEPT ![self] = Underlying0]
         /\ V2' = [V2 EXCEPT ![self] = observations]
         /\ UNCHANGED V3

UponUnderlying1(self) ==
    /\ self \in Correct
    /\ V1[self] \in SentLocations
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ HeardEnough(observations)
         /\ LowerSupport(observations, 1)
         /\ ~LowerSupport(observations, 0)
         /\ NoHighSupport(observations)
         /\ V1' = [V1 EXCEPT ![self] = Underlying1]
         /\ V2' = [V2 EXCEPT ![self] = observations]
         /\ UNCHANGED V3

UponUnderlyingUndecided(self) ==
    /\ self \in Correct
    /\ V1[self] \in SentLocations
    /\ \E observations \in SUBSET (V3 \cup FaultyVotes) :
         /\ V2[self] \subseteq observations
         /\ HeardEnough(observations)
         /\ LowerSupport(observations, 0)
         /\ LowerSupport(observations, 1)
         /\ NoHighSupport(observations)
         /\ V1' = [V1 EXCEPT ![self] =
                         IF OriginalValue(self) = 0
                         THEN Underlying0
                         ELSE Underlying1]
         /\ V2' = [V2 EXCEPT ![self] = observations]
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

A1(self) == Step(self)

Next == \E self \in Correct : A1(self)

Init ==
    /\ V1 \in [Correct -> {Propose0, Propose1}]
    /\ V2 = [self \in Correct |-> {}]
    /\ V3 = {}

Decisions0 == {self \in Correct : V1[self] = Decided0}
Decisions1 == {self \in Correct : V1[self] = Decided1}
UnderlyingCalls0 == {self \in Correct : V1[self] = Underlying0}
UnderlyingCalls1 == {self \in Correct : V1[self] = Underlying1}

Agreement ==
    ~(Decisions0 # {} /\ Decisions1 # {})

Lemma3_0 ==
    (Decisions0 # {}) => (UnderlyingCalls1 = {})

Lemma3_1 ==
    (Decisions1 # {}) => (UnderlyingCalls0 = {})

AllInput0 == \A self \in Correct : OriginalValue(self) = 0
AllInput1 == \A self \in Correct : OriginalValue(self) = 1

Lemma4_0 ==
    AllInput0 =>
        /\ Decisions1 = {}
        /\ UnderlyingCalls1 = {}

Lemma4_1 ==
    AllInput1 =>
        /\ Decisions0 = {}
        /\ UnderlyingCalls0 = {}

TypeOK ==
    /\ V1 \in [Correct -> Locations]
    /\ V2 \in [Correct -> SUBSET Votes]
    /\ V3 \subseteq CorrectVotes
    /\ \A self \in Correct :
         /\ (Vote(self, 0) \in V3) = (V1[self] \in After0Locations)
         /\ (Vote(self, 1) \in V3) = (V1[self] \in After1Locations)
         /\ V2[self] \subseteq (V3 \cup FaultyVotes)

Safety ==
    /\ Agreement
    /\ Lemma3_0
    /\ Lemma3_1
    /\ Lemma4_0
    /\ Lemma4_1

Spec == Init /\ [][Next]_vars

\* These aliases keep the complete observable interface available.
O1 == Processes
O2 == Correct
O3 == Faulty
O4 == Values
O5 == Votes
O6 == CorrectVotes
O7 == FaultyVotes
O8 == Locations
O9 == SentLocations
O10 == After0Locations
O11(self) == OriginalValue(self)
O12 == OneStep0
O13(self) == Receive(self)
O14(self) == UponV0(self)
O15(self) == UponV1(self)
O16(self) == UponOneStep0(self)
O17(self) == UponOneStep1(self)
O18(self) == UponUnderlying0(self)
O19(self) == UponUnderlying1(self)
O20 == Lemma3_0
O21 == Lemma3_1
O22(self) == UponUnderlyingUndecided(self)
O23(self) == Step(self)
O24(self) == Step(self)

=============================================================================
