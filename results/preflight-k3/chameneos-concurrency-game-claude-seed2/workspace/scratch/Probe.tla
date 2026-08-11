---- MODULE Probe ----
EXTENDS Solution
SumC == O7([c \in O1 |-> V1[c].meetings], O1)

ASSUME /\ O3("blue", "red") = "yellow"
       /\ O3("red", "blue") = "yellow"
       /\ O3("blue", "yellow") = "red"
       /\ O3("yellow", "red") = "blue"
       /\ O3("red", "red") = "red"
       /\ O3("yellow", "yellow") = "yellow"
       /\ O7([x \in 1..3 |-> x * 2], 1..3) = 12
       /\ O7([x \in 1..3 |-> x], {}) = 0
P1 == V3 # N                          \* expect VIOLATED (N meetings reachable)
P2 == \E c \in O1 : V1[c].color # O4  \* expect VIOLATED (all creatures fade)
P3 == SumC = 2 * V3                   \* expect HOLDS
P4 == (V2 # O6) => (V3 < N)           \* expect HOLDS
P5 == V3 <= N                         \* expect HOLDS
P6 == \A c \in O1 : V1[c].meetings <= N            \* expect HOLDS
P7 == ~(V3 = 2 /\ \E c \in O1 : V1[c].meetings = 2) \* expect VIOLATED
P8 == ~(\E a, b \in O1 : /\ a # b
                         /\ V1[a].color \in O2
                         /\ V1[b].color \in O2
                         /\ V1[a].color # V1[b].color
                         /\ V3 > 0)                 \* expect VIOLATED
P9 == \A c \in O1 : V1[c].color = O4 => V3 >= N     \* expect HOLDS
====
