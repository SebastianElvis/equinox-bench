------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Integers, Naturals, FiniteSets

HiddenVars == <<round, parent, votes, locked, maxVoted>>
HReplica == Correct \cup Faulty
HProposed(block) == block \in Block /\ round[block] # -1
HCertified(block) == HProposed(block) /\ votes[block] \in Quorums

RECURSIVE HAncestorAt(_, _, _)
HAncestorAt(depth, ancestor, descendant) ==
    IF depth = 0
    THEN ancestor = descendant
    ELSE ancestor = descendant
         \/ HAncestorAt(depth - 1, ancestor, parent[descendant])

HAncestor(ancestor, descendant) ==
    HAncestorAt(Cardinality(Block), ancestor, descendant)

HTwoLink(start, tip) ==
    /\ parent[parent[tip]] = start
    /\ round[tip] <= round[parent[tip]] + 1
    /\ round[parent[tip]] <= round[start] + 1

HCommitted(block) ==
    \E tip \in Block : HTwoLink(block, tip) /\ HCertified(tip)

HiddenSafety ==
    /\ TypeOK
    /\ round[Genesis] = 0
    /\ parent[Genesis] = Genesis
    /\ \A block \in Block :
         /\ HProposed(block) => HCertified(parent[block])
         /\ (~HProposed(block)) => parent[block] = block
         /\ parent[block] = block \/ round[parent[block]] < round[block]
    /\ \A replica \in Correct :
         /\ HProposed(locked[replica])
         /\ round[locked[replica]] <= maxVoted[replica]
         /\ \A block \in Block :
              replica \in votes[block] =>
                /\ HProposed(block)
                /\ maxVoted[replica] >= round[block]
                /\ round[locked[replica]] >= round[parent[parent[block]]]
    /\ \A left, right \in Block :
         HCommitted(left) /\ HCommitted(right) =>
           HAncestor(left, right) \/ HAncestor(right, left)

ReachProposal == Cardinality({block \in Block : HProposed(block)}) > 1
ReachCorrectVote ==
    \E replica \in Correct, block \in Block \ {Genesis} :
      replica \in votes[block]
ReachFaultyVote ==
    \E replica \in Faulty, block \in Block \ {Genesis} :
      replica \in votes[block]
ReachFaultyEquivocation ==
    \E replica \in Faulty, left, right \in Block :
      /\ left # right
      /\ round[left] = round[right]
      /\ round[left] > 0
      /\ replica \in votes[left] \cap votes[right]
ReachCertificate ==
    \E block \in Block \ {Genesis} : HCertified(block)
ReachFork ==
    \E left, right \in Block :
      /\ left # right
      /\ HProposed(left) /\ HProposed(right)
      /\ parent[left] = parent[right]
ReachLockAdvance ==
    \E replica \in Correct : locked[replica] # Genesis
ReachCommit ==
    \E block \in Block \ {Genesis} : HCommitted(block)
ReachAllVotes ==
    \E block \in Block \ {Genesis} : votes[block] = HReplica

NoProposal == ~ReachProposal
NoCorrectVote == ~ReachCorrectVote
NoFaultyVote == ~ReachFaultyVote
NoFaultyEquivocation == ~ReachFaultyEquivocation
NoCertificate == ~ReachCertificate
NoFork == ~ReachFork
NoLockAdvance == ~ReachLockAdvance
NoCommit == ~ReachCommit
NoAllVotes == ~ReachAllVotes

=============================================================================
