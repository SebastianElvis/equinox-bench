---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANT N

Nodes == 1..N
Identities == Nodes
States == {"candidate", "lost", "won"}
Locations == {"send", "receive"}

VARIABLES V2, V3, V1, V4

vars == <<V2, V3, V1, V4>>

Successor(node) == IF node = N THEN 1 ELSE node + 1
Identity(node) == node

Candidates == {node \in Nodes : V3[node] = "candidate"}
Winners == {node \in Nodes : V3[node] = "won"}

\* This operator removes a message at node and adds it at its successor.
\* The separate cases also give the correct set update in a one-node ring.
ForwardedInboxes(node, message) ==
    [other \in Nodes |->
        IF other = node /\ other = Successor(node) THEN
            (V4[other] \ {message}) \cup {message}
        ELSE IF other = node THEN
            V4[other] \ {message}
        ELSE IF other = Successor(node) THEN
            V4[other] \cup {message}
        ELSE
            V4[other]]

Init ==
    /\ N \in Nat \ {0}
    /\ V2 \in SUBSET Nodes
    /\ V3 = [node \in Nodes |->
                IF node \in V2 THEN "candidate" ELSE "lost"]
    /\ V1 = [node \in Nodes |-> "send"]
    /\ V4 = [node \in Nodes |-> {}]

\* A1 is the initial action for one nondeterministically selected node.
A1 ==
    \E node \in Nodes :
        /\ V1[node] = "send"
        /\ V1' = [V1 EXCEPT ![node] = "receive"]
        /\ IF node \in V2
              THEN V4' = [V4 EXCEPT
                              ![Successor(node)] = @ \cup {Identity(node)}]
              ELSE V4' = V4
        /\ UNCHANGED <<V2, V3>>

\* A2 forwards a message after its receiver has lost the election.
A2(node) ==
    \E message \in V4[node] :
        /\ node \in Nodes
        /\ V1[node] = "receive"
        /\ V3[node] = "lost"
        /\ V3' = V3
        /\ V4' = ForwardedInboxes(node, message)
        /\ UNCHANGED <<V2, V1>>

\* A3 makes a candidate lose when it receives a smaller identity.
A3(node) ==
    \E message \in V4[node] :
        /\ node \in Nodes
        /\ V1[node] = "receive"
        /\ V3[node] = "candidate"
        /\ message < Identity(node)
        /\ V3' = [V3 EXCEPT ![node] = "lost"]
        /\ V4' = ForwardedInboxes(node, message)
        /\ UNCHANGED <<V2, V1>>

\* A4 discards a larger identity, or elects the candidate on its own identity.
A4(node) ==
    \E message \in V4[node] :
        /\ node \in Nodes
        /\ V1[node] = "receive"
        /\ V3[node] = "candidate"
        /\ message >= Identity(node)
        /\ V4' = [V4 EXCEPT ![node] = @ \ {message}]
        /\ IF message = Identity(node)
              THEN V3' = [V3 EXCEPT ![node] = "won"]
              ELSE V3' = V3
        /\ UNCHANGED <<V2, V1>>

NodeAction(node) ==
    /\ node \in Nodes
    /\ (
        /\ V1[node] = "send"
        /\ V1' = [V1 EXCEPT ![node] = "receive"]
        /\ IF node \in V2
              THEN V4' = [V4 EXCEPT
                              ![Successor(node)] = @ \cup {Identity(node)}]
              ELSE V4' = V4
        /\ UNCHANGED <<V2, V3>>
       )
       \/ A2(node)
       \/ A3(node)
       \/ A4(node)

Next == A1 \/ \E node \in Nodes : A2(node) \/ A3(node) \/ A4(node)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A node \in Nodes : WF_vars(NodeAction(node))

\* A winner is the smallest-identity initiator, and all other nodes lost.
O1 ==
    \A node \in Nodes :
        V3[node] = "won" =>
            /\ node \in V2
            /\ \A initiator \in V2 : Identity(node) <= Identity(initiator)
            /\ \A other \in Nodes \ {node} : V3[other] = "lost"

\* Auxiliary observable predicates.  They state useful protocol facts.
O2 == Candidates \subseteq V2

O3 == Candidates # {} ~> Winners # {}

O4 == Winners \subseteq V2

O5 == Cardinality(Winners) <= 1

O6 == \A node \in Nodes :
          V3[node] = "lost" \/ V3[node] = "candidate" \/ V3[node] = "won"

O7 ==
    /\ V2 \subseteq Nodes
    /\ V3 \in [Nodes -> States]
    /\ V1 \in [Nodes -> Locations]
    /\ V4 \in [Nodes -> SUBSET Identities]

O8(node) ==
    node \in Nodes =>
        /\ V3[node] = "candidate" => node \in V2
        /\ V3[node] = "won" => node \in V2

=============================================================================
