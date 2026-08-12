---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

V5EmptyInv == V5 = {}
V9EmptyInv == V9 = {}
V5NeverFreeable == \A a \in V5 : Pinned(a)
=============================================================================
