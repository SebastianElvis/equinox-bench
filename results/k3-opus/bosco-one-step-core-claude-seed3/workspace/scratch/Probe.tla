---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

NoD0 == \A i \in Corr : pc[i] # "D0"
NoD1 == \A i \in Corr : pc[i] # "D1"
NoU0 == \A i \in Corr : pc[i] # "U0"
NoU1 == \A i \in Corr : pc[i] # "U1"

\* the "exactly one value" underlying case, for each value
NoUnd0Case == \A i \in Corr :
   ~ ( /\ pc[i] \in {"S0","S1"} /\ HeardEnough(rcvd[i]) /\ NoOneStep(rcvd[i])
       /\ LowThreshold(rcvd[i], 0) /\ ~ LowThreshold(rcvd[i], 1) )
NoUnd1Case == \A i \in Corr :
   ~ ( /\ pc[i] \in {"S0","S1"} /\ HeardEnough(rcvd[i]) /\ NoOneStep(rcvd[i])
       /\ LowThreshold(rcvd[i], 1) /\ ~ LowThreshold(rcvd[i], 0) )

\* the "both values" (undecided) underlying case
NoUndecidedCase == \A i \in Corr :
   ~ ( /\ pc[i] \in {"S0","S1"} /\ HeardEnough(rcvd[i]) /\ NoOneStep(rcvd[i])
       /\ LowThreshold(rcvd[i], 0) /\ LowThreshold(rcvd[i], 1) )

\* the "neither value" case (should be unreachable when N = 4, T = 1)
NoNeitherCase == \A i \in Corr :
   ~ ( /\ pc[i] \in {"S0","S1"} /\ HeardEnough(rcvd[i])
       /\ ~ LowThreshold(rcvd[i], 0) /\ ~ LowThreshold(rcvd[i], 1) )

\* a process adopting the value opposite to its own proposal
NoCrossAdopt == \A i \in Corr : ~ (pc[i] = "U1" /\ << i, 0 >> \in sent)

\* two correct processes deciding the same value in one step
NotBothDecide == ~ (\E i, j \in Corr : i # j /\ pc[i] = "D0" /\ pc[j] = "D0")

\* a decision and an underlying call with the same value coexisting
NoMix == ~ (\E i, j \in Corr : pc[i] = "D0" /\ pc[j] = "U0")

\* equivocation by the faulty process is observed
NoEquivocation == \A i \in Corr :
   ~ (\E p \in Faulty : << p, 0 >> \in rcvd[i] /\ << p, 1 >> \in rcvd[i])
=======================================================================
