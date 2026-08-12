--------------------------------- MODULE Probe2 ---------------------------------
EXTENDS Solution

\* Same state machine, but without the fairness condition: the level 2
\* liveness must then fail, otherwise O20 would not really be checked.
SpecNF == Init /\ [][Next]_vars
=============================================================================
