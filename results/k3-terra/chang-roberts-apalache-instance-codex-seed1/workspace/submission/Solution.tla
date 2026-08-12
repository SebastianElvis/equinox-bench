---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, Id

VARIABLES V2, V3, V1, V4

NVal == 3

IdVal == <<3, 1, 2>>

O4 == 1..N

O2 == {"candidate", "lost", "won"}

O5 == [O4 -> BOOLEAN]

O6 == [O4 -> SUBSET {Id[self] : self \in O4}]

O7 == [O4 -> O2]

O9(n) == IF n = N THEN 1 ELSE n + 1

ASSUME /\ N \in Nat \ {0}
       /\ Id \in [O4 -> Nat]
       /\ \A i, j \in O4 : Id[i] = Id[j] => i = j

Init ==
    /\ V2 = [self \in O4 |-> {}]
    /\ V3 = [self \in O4 |-> FALSE]
    /\ V1 = FALSE
    /\ V4 \in [O4 -> {"candidate", "lost"}]
    /\ \E self \in O4 : V4[self] = "candidate"

\* Each candidate sends its identity before message processing starts.
A2(self) ==
    /\ ~V1
    /\ V4[self] = "candidate"
    /\ ~V3[self]
    /\ V2' = [V2 EXCEPT ![O9(self)] = @ \cup {Id[self]}]
    /\ V3' = [V3 EXCEPT ![self] = TRUE]
    /\ UNCHANGED <<V1, V4>>

\* The initial-send phase ends after every candidate has sent.
A1 ==
    /\ ~V1
    /\ \A self \in O4 : V4[self] = "lost" \/ V3[self]
    /\ V1' = TRUE
    /\ UNCHANGED <<V2, V3, V4>>

\* A lost node forwards one message from its inbox.
A3(self) ==
    /\ V1
    /\ V4[self] = "lost"
    /\ V2[self] # {}
    /\ \E m \in V2[self] :
          /\ V2' =
                IF O9(self) = self
                THEN V2
                ELSE [V2 EXCEPT ![self] = @ \ {m},
                                ![O9(self)] = @ \cup {m}]
    /\ UNCHANGED <<V3, V1, V4>>

\* A candidate processes one message from its inbox.
A4(self) ==
    /\ V1
    /\ V4[self] = "candidate"
    /\ V3[self]
    /\ V2[self] # {}
    /\ \E m \in V2[self] :
          IF m < Id[self]
          THEN /\ V2' =
                    IF O9(self) = self
                    THEN V2
                    ELSE [V2 EXCEPT ![self] = @ \ {m},
                                    ![O9(self)] = @ \cup {m}]
               /\ V4' = [V4 EXCEPT ![self] = "lost"]
          ELSE IF m = Id[self]
               THEN /\ V2' = [V2 EXCEPT ![self] = @ \ {m}]
                    /\ V4' = [V4 EXCEPT ![self] = "won"]
               ELSE /\ V2' = [V2 EXCEPT ![self] = @ \ {m}]
                    /\ UNCHANGED V4
    /\ UNCHANGED <<V3, V1>>

Next ==
    \/ A1
    \/ \E self \in O4 : A2(self) \/ A3(self) \/ A4(self)

O8 ==
    /\ V2 \in O6
    /\ V3 \in O5
    /\ V1 \in BOOLEAN
    /\ V4 \in O7

O1 ==
    \A self \in O4 :
        V4[self] = "won" =>
            /\ V3[self]
            /\ \A other \in O4 : V3[other] => Id[self] <= Id[other]

O3 ==
    \A i, j \in O4 :
        V4[i] = "won" /\ V4[j] = "won" => i = j

Spec ==
    /\ Init
    /\ [][Next]_<<V2, V3, V1, V4>>
    /\ WF_<<V2, V3, V1, V4>>(A1)
    /\ \A self \in O4 :
          /\ WF_<<V2, V3, V1, V4>>(A2(self))
          /\ WF_<<V2, V3, V1, V4>>(A3(self))
          /\ WF_<<V2, V3, V1, V4>>(A4(self))

=================================================
