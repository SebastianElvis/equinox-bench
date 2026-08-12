---- MODULE Probe ----
EXTENDS Solution

P1 == V5 = {}                                   \* pending free reachable?
P2 == V9 = {}                                   \* failed reservation reachable?
P3 == V4 = FALSE                                \* recovery reachable?
P4 == V8 = {}                                   \* publication reachable?
P5 == V6 = {}                                   \* registration reachable?
P6 == ~(ENABLED A3)                             \* reader removal enabled?
P7 == ~(ENABLED A9)                             \* reservation return enabled?
P8 == ~(ENABLED A2)                             \* drain enabled?
P9 == ~(\E k \in Key : ENABLED A4(k))           \* delete enabled?
P10 == ~(V4 /\ V3 # {})                         \* recovery with live pages?
P11 == ~(V5 # {} /\ V8 = {} /\ V6 = {})         \* retired page outliving its reader?
P12 == ~(V9 # {} /\ V5 # {})                    \* failed reservation beside pending free?
P13 == ~(\E s \in V8 : s.txn < V1)              \* stale published snapshot?
P14 == ~(\E s \in V6 : \E k \in Key :
            s.view[k] # NONE /\ s.view[k] \notin RootAddrs)   \* registering view of a retired page?
====
