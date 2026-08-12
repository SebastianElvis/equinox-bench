---- MODULE Probe ----
EXTENDS Solution

\* Bounded version of O1, used as an initial predicate to test inductiveness.
IndInit == /\ V1 \in [O4 -> BOOLEAN]
           /\ V2 \in [O4 -> 0..3]
           /\ V3 \in BOOLEAN
           /\ V3 => O11

\* Negations, used to probe reachability (each is expected to be violated).
NoDetect == ~ V3
NoTermination == ~ O11
NoPending == \A n \in O4 : V2[n] = 0
NoTwoActive == ~ (\E i, j \in O4 : i # j /\ V1[i] /\ V1[j])
NoDetectAfterStart == ~ (V3 /\ O11)

\* All nodes busy, nothing detected: a starting point for coverage probes.
InitActive == /\ V1 = [n \in O4 |-> TRUE]
              /\ V2 = [n \in O4 |-> 0]
              /\ V3 = FALSE

\* Expected to be violated: every action can occur on the way to detection.
NoFullRun == ~ (V3 /\ \A n \in O4 : V2[n] = 0)

\* Sanity check of the trace invariant O7 on two hand-made histories: H1
\* resurrects a terminated computation, H2 does not.
H1 == << [V1 |-> [n \in O4 |-> FALSE], V2 |-> [n \in O4 |-> 0], V3 |-> FALSE],
         [V1 |-> [n \in O4 |-> TRUE],  V2 |-> [n \in O4 |-> 0], V3 |-> FALSE] >>
H2 == << [V1 |-> [n \in O4 |-> TRUE],  V2 |-> [n \in O4 |-> 0], V3 |-> FALSE],
         [V1 |-> [n \in O4 |-> FALSE], V2 |-> [n \in O4 |-> 0], V3 |-> TRUE] >>
TraceProbeOK == O7(H2) /\ ~ O7(H1)
====
