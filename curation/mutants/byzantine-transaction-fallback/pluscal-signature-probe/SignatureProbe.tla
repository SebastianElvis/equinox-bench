------------------------- MODULE SignatureProbe -------------------------
EXTENDS Naturals

CONSTANTS Tx, Shard

RealDecisions == {"commit", "abort"}

(* --algorithm SignatureProbe {
variables phase = [t \in Tx |-> "voting"],
          commitVotes = [t \in Tx |-> [s \in Shard |-> 0]],
          abortVotes = [t \in Tx |-> [s \in Shard |-> 0]];

process (VoteCollector \in
           {<<"vote", t, s, d>> :
              t \in Tx, s \in Shard, d \in RealDecisions}) {
CollectVote:
  await phase[self[2]] = "voting";
  if (self[4] = "commit") {
    commitVotes[self[2]][self[3]] :=
      commitVotes[self[2]][self[3]] + 1;
  } else {
    abortVotes[self[2]][self[3]] :=
      abortVotes[self[2]][self[3]] + 1;
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "5d0ac82" /\ chksum(tla) = "dc2b9381")
VARIABLES phase, commitVotes, abortVotes, pc

vars == << phase, commitVotes, abortVotes, pc >>

ProcSet == ({<<"vote", t, s, d>> :
               t \in Tx, s \in Shard, d \in RealDecisions})

Init == (* Global variables *)
        /\ phase = [t \in Tx |-> "voting"]
        /\ commitVotes = [t \in Tx |-> [s \in Shard |-> 0]]
        /\ abortVotes = [t \in Tx |-> [s \in Shard |-> 0]]
        /\ pc = [self \in ProcSet |-> "CollectVote"]

CollectVote(self) == /\ pc[self] = "CollectVote"
                     /\ phase[self[2]] = "voting"
                     /\ IF self[4] = "commit"
                           THEN /\ commitVotes' = [commitVotes EXCEPT ![self[2]][self[3]] = commitVotes[self[2]][self[3]] + 1]
                                /\ UNCHANGED abortVotes
                           ELSE /\ abortVotes' = [abortVotes EXCEPT ![self[2]][self[3]] = abortVotes[self[2]][self[3]] + 1]
                                /\ UNCHANGED commitVotes
                     /\ pc' = [pc EXCEPT ![self] = "Done"]
                     /\ phase' = phase

VoteCollector(self) == CollectVote(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"vote", t, s, d>> :
                        t \in Tx, s \in Shard, d \in RealDecisions}: VoteCollector(self))
           \/ Terminating

Spec == Init /\ [][Next]_vars

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION 

=======================================================================
