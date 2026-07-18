------------------------------ MODULE Solution ------------------------------
EXTENDS Integers, Naturals, FiniteSets

CONSTANTS Correct, Faulty, Block, Genesis, Quorums, MaxRound, MaxProposed

Replica == Correct \cup Faulty
Rounds == -1..MaxRound
VARIABLES round, parent, votes, locked, maxVoted
vars == <<round, parent, votes, locked, maxVoted>>

Assumptions ==
    /\ Correct # {}
    /\ Correct \cap Faulty = {}
    /\ Genesis \in Block
    /\ MaxRound \in Nat \ {0}
    /\ MaxProposed \in 1..Cardinality(Block)
    /\ \A Q \in Quorums : Q \subseteq Replica
    /\ Replica \in Quorums
    /\ \A Q \in Quorums, S \in SUBSET Replica :
         Q \subseteq S => S \in Quorums
    /\ \A Q1, Q2 \in Quorums :
         (Q1 \cap Q2 \cap Correct) # {}

Proposed(block) == block \in Block /\ round[block] # -1
ProposedBlocks == {block \in Block : Proposed(block)}
Certified(block) == Proposed(block) /\ votes[block] \in Quorums

TypeOK ==
    /\ Assumptions
    /\ round \in [Block -> Rounds]
    /\ parent \in [Block -> Block]
    /\ votes \in [Block -> SUBSET Replica]
    /\ locked \in [Replica -> Block]
    /\ maxVoted \in [Replica -> 0..MaxRound]

Init ==
    /\ round = [block \in Block |-> IF block = Genesis THEN 0 ELSE -1]
    /\ parent = [block \in Block |-> block]
    /\ votes = [block \in Block |-> IF block = Genesis THEN Replica ELSE {}]
    /\ locked = [replica \in Replica |-> Genesis]
    /\ maxVoted = [replica \in Replica |-> 0]

Propose(block, parentBlock, newRound) ==
    /\ block \in Block
    /\ parentBlock \in Block
    /\ ~Proposed(block)
    /\ Certified(parentBlock)
    /\ newRound \in 1..MaxRound
    /\ newRound > round[parentBlock]
    /\ Cardinality(ProposedBlocks) < MaxProposed
    /\ round' = [round EXCEPT ![block] = newRound]
    /\ parent' = [parent EXCEPT ![block] = parentBlock]
    /\ votes' = [votes EXCEPT ![block] = @ \cup {CHOOSE replica \in Correct : TRUE}]
    /\ UNCHANGED <<locked, maxVoted>>

Vote(replica, block) ==
    /\ replica \in Replica
    /\ Proposed(block)
    /\ \/ replica \in Faulty
       \/ /\ replica \in Correct
          /\ round[block] > maxVoted[replica]
          /\ round[locked[replica]] <= round[parent[block]]
    /\ votes' = [votes EXCEPT ![block] = @ \cup {replica}]
    /\ maxVoted' = [maxVoted EXCEPT ![replica] = round[block]]
    /\ locked' =
         IF round[parent[parent[block]]] > round[locked[replica]]
         THEN [locked EXCEPT ![replica] = parent[parent[block]]]
         ELSE locked
    /\ UNCHANGED <<round, parent>>

Next ==
    \/ \E block, parentBlock \in Block, newRound \in 1..MaxRound :
         Propose(block, parentBlock, newRound)
    \/ \E replica \in Replica, block \in Block : Vote(replica, block)

Spec == Init /\ [][Next]_vars

RECURSIVE AncestorAt(_, _, _)

AncestorAt(depth, ancestor, descendant) ==
    IF depth = 0
    THEN ancestor = descendant
    ELSE ancestor = descendant
         \/ AncestorAt(depth - 1, ancestor, parent[descendant])

Ancestor(ancestor, descendant) ==
    AncestorAt(Cardinality(Block), ancestor, descendant)

TwoLink(start, tip) ==
    /\ parent[parent[tip]] = start
    /\ round[tip] <= round[parent[tip]] + 1
    /\ round[parent[tip]] <= round[start] + 1

Committed(block) ==
    \E tip \in Block : TwoLink(block, tip) /\ Certified(tip)

Safety ==
    \A left, right \in Block :
      Committed(left) /\ Committed(right) =>
        Ancestor(left, right) \/ Ancestor(right, left)

StateConstraint == Cardinality(ProposedBlocks) <= MaxProposed

=============================================================================
