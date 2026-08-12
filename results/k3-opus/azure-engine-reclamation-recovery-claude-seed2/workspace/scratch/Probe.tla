---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

\* Each probe is expected to FAIL, witnessing that the situation is reachable.

\* P1: an address is retired while still pinned.
P1 == V5 = {}

\* P2: a pending address is really pinned by a live reader.
P2 == ~(\E l \in V5 : O8(l) > 0)

\* P3: a published reader still sees a page the root no longer maps.
P3 == ~(\E s \in V8 : \E k \in Key : s.view[k] # NONE /\ s.view[k] # V7[k])

\* P4: recovery from a state with a leaked failed-write reservation.
P4 == ~(V4 /\ V1 > 1 /\ \E k \in Key : V7[k] # NONE)

\* P5: a failed reservation coexists with a pending free.
P5 == ~(V9 # {} /\ V5 # {})

\* P6: pending set drained back to empty after having been non-empty
\*     (witnessed by all pages free again while a commit happened).
P6 == ~(V1 > 2 /\ V5 = {} /\ V2 = LBA)

\* P7: two live readers at once, one registering and one published.
P7 == ~(V6 # {} /\ V8 # {})

\* P8: readers with different captured transactions.
P8 == ~(\E s \in V6 \cup V8 : \E t \in V6 \cup V8 : s.txn # t.txn)

\* P9: the allocator is completely exhausted.
P9 == V2 # {}

\* P10: a delete empties a mapping after a commit.
P10 == ~(V1 > 2 /\ \A k \in Key : V7[k] = NONE)
======================================================================
