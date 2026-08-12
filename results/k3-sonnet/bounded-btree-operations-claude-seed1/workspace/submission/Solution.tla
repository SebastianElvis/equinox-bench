---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS
    Vals, MaxKey, MaxNode, MaxOccupancy,
    READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT, ADD_TO_LEAF,
    SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF

VARIABLES V9, V4, V5, V2, V6, V12, V3, V11, V7, V1, V8, V10

vars == <<V9, V4, V5, V2, V6, V12, V3, V11, V7, V1, V8, V10>>

ControlStates == {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT, ADD_TO_LEAF,
                   SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF}

ASSUME Cardinality(ControlStates) = 10

Keys == 1..MaxKey
NodeIds == 1..MaxNode

O17 == "NIL"
O15 == "MISSING"
O18 == "ok"
O11 == "error"

IsFree(n) == V4[n] = "leaf" /\ V5[n] = {}
FreeNodes == {n \in NodeIds : IsFree(n)}
IsFull(n) == Cardinality(V5[n]) >= MaxOccupancy

Min(S) == CHOOSE x \in S : \A y \in S : x <= y

RECURSIVE SortedSeqOf(_)
SortedSeqOf(S) == IF S = {} THEN <<>>
                   ELSE LET m == Min(S) IN <<m>> \o SortedSeqOf(S \ {m})

LowerBiasedMedian(S) ==
    LET seq == SortedSeqOf(S)
        m == Cardinality(S)
    IN seq[(m \div 2) + 1]

RouteChild(n, key) ==
    LET candidates == {k \in V5[n] : k > key} IN
    IF candidates = {} THEN V6[n] ELSE V2[n][Min(candidates)]

RECURSIVE FindLeafFrom(_, _)
FindLeafFrom(n, key) == IF V4[n] = "leaf" THEN n ELSE FindLeafFrom(RouteChild(n, key), key)

FindLeaf(key) == FindLeafFrom(V9, key)

Parent(n) ==
    LET ps == {p \in NodeIds : V4[p] = "inner" /\ (V6[p] = n \/ \E k \in V5[p] : V2[p][k] = n)} IN
    IF ps = {} THEN O17 ELSE CHOOSE p \in ps : TRUE

RECURSIVE SubtreeKeys(_)
SubtreeKeys(n) ==
    IF V4[n] = "leaf" THEN V5[n]
    ELSE (UNION {SubtreeKeys(V2[n][k]) : k \in V5[n]}) \cup
         (IF V6[n] = O17 THEN {} ELSE SubtreeKeys(V6[n]))

RECURSIVE WalkUp(_)
WalkUp(seq) ==
    LET top == seq[Len(seq)]
        p == Parent(top)
    IN IF p = O17 THEN seq
       ELSE IF IsFull(p) THEN WalkUp(Append(seq, p))
            ELSE seq

Init ==
    /\ V4 = [n \in NodeIds |-> "leaf"]
    /\ V5 = [n \in NodeIds |-> {}]
    /\ V2 = [n \in NodeIds |-> [k \in Keys |-> O17]]
    /\ V6 = [n \in NodeIds |-> O17]
    /\ V12 = [n \in NodeIds |-> [k \in Keys |-> O17]]
    /\ V9 \in NodeIds
    /\ V3 = O17
    /\ V11 = <<>>
    /\ V7 = READY
    /\ V1 = O17
    /\ V8 = O17
    /\ V10 = O17

A3(key) ==
    /\ V7 = READY
    /\ V7' = GET_VALUE
    /\ V1' = key
    /\ V8' = O17
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A4 ==
    /\ V7 = GET_VALUE
    /\ LET leaf == FindLeaf(V1) IN
        /\ V10' = IF V1 \in V5[leaf] THEN V12[leaf][V1] ELSE O15
        /\ V3' = leaf
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V1, V8, V11>>

A10(key, val) ==
    /\ V7 = READY
    /\ V1' = key
    /\ V8' = val
    /\ V3' = FindLeaf(key)
    /\ V7' = UPDATE_LEAF
    /\ V10' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A9 ==
    /\ V7 = UPDATE_LEAF
    /\ IF V1 \in V5[V3]
       THEN /\ V12' = [V12 EXCEPT ![V3] = [V12[V3] EXCEPT ![V1] = V8]]
            /\ V10' = O18
       ELSE /\ V12' = V12
            /\ V10' = O11
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V3, V11, V1, V8>>

A5(key, val) ==
    /\ V7 = READY
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ V7' = FIND_LEAF_TO_ADD
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A2 ==
    /\ V7 = FIND_LEAF_TO_ADD
    /\ LET leaf == FindLeaf(V1) IN
        /\ V3' = leaf
        /\ IF Cardinality(V5[leaf]) < MaxOccupancy
           THEN /\ V7' = ADD_TO_LEAF
                /\ V11' = <<>>
           ELSE /\ V7' = WHICH_TO_SPLIT
                /\ V11' = <<leaf>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V1, V8, V10>>

A1 ==
    /\ V7 = ADD_TO_LEAF
    /\ IF V1 \in V5[V3]
       THEN /\ V10' = O11
            /\ V5' = V5
            /\ V12' = V12
       ELSE /\ V10' = O18
            /\ V5' = [V5 EXCEPT ![V3] = V5[V3] \cup {V1}]
            /\ V12' = [V12 EXCEPT ![V3] = [V12[V3] EXCEPT ![V1] = V8]]
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V2, V6, V3, V11, V1, V8>>

A11 ==
    /\ V7 = WHICH_TO_SPLIT
    /\ LET final == WalkUp(V11)
           top == final[Len(final)]
           p == Parent(top)
       IN /\ V11' = final
          /\ V7' = IF p = O17
                   THEN IF V4[top] = "leaf" THEN SPLIT_ROOT_LEAF ELSE SPLIT_ROOT_INNER
                   ELSE IF Len(final) = 1 THEN SPLIT_LEAF ELSE SPLIT_INNER
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V1, V8, V10>>

A6 ==
    /\ V7 = SPLIT_LEAF
    /\ LET leaf == V11[1]
           p == Parent(leaf)
           pivot == LowerBiasedMedian(V5[leaf])
           rightKeys == {k \in V5[leaf] : k >= pivot}
           leftKeys == V5[leaf] \ rightKeys
       IN /\ Cardinality(FreeNodes) >= 2
          /\ \E r \in FreeNodes \ {leaf} :
              /\ V4' = [V4 EXCEPT ![r] = "leaf"]
              /\ V5' = [V5 EXCEPT ![leaf] = leftKeys, ![r] = rightKeys, ![p] = V5[p] \cup {pivot}]
              /\ V12' = [V12 EXCEPT ![leaf] = [k \in Keys |-> IF k \in leftKeys THEN V12[leaf][k] ELSE O17],
                                    ![r] = [k \in Keys |-> IF k \in rightKeys THEN V12[leaf][k] ELSE O17]]
              /\ IF V6[p] = leaf
                 THEN /\ V6' = [V6 EXCEPT ![p] = r]
                      /\ V2' = [V2 EXCEPT ![p] = [V2[p] EXCEPT ![pivot] = leaf]]
                 ELSE /\ V6' = V6
                      /\ V2' = [V2 EXCEPT ![p] = [V2[p] EXCEPT ![pivot] = leaf,
                                                   ![CHOOSE k \in V5[p] : V2[p][k] = leaf] = r]]
              /\ V9' = V9
              /\ V3' = IF V1 >= pivot THEN r ELSE leaf
              /\ V11' = <<>>
              /\ V7' = ADD_TO_LEAF
              /\ UNCHANGED <<V1, V8, V10>>

A8 ==
    /\ V7 = SPLIT_ROOT_LEAF
    /\ LET root == V9
           pivot == LowerBiasedMedian(V5[root])
           rightKeys == {k \in V5[root] : k >= pivot}
           leftKeys == V5[root] \ rightKeys
       IN /\ Cardinality(FreeNodes) >= 3
          /\ \E newRoot, r \in FreeNodes :
              /\ newRoot # r
              /\ V4' = [V4 EXCEPT ![newRoot] = "inner", ![r] = "leaf"]
              /\ V5' = [V5 EXCEPT ![root] = leftKeys, ![r] = rightKeys, ![newRoot] = {pivot}]
              /\ V2' = [V2 EXCEPT ![newRoot] = [k \in Keys |-> IF k = pivot THEN root ELSE O17]]
              /\ V6' = [V6 EXCEPT ![newRoot] = r]
              /\ V12' = [V12 EXCEPT ![root] = [k \in Keys |-> IF k \in leftKeys THEN V12[root][k] ELSE O17],
                                    ![r] = [k \in Keys |-> IF k \in rightKeys THEN V12[root][k] ELSE O17]]
              /\ V9' = newRoot
              /\ V3' = IF V1 >= pivot THEN r ELSE root
              /\ V11' = <<>>
              /\ V7' = ADD_TO_LEAF
              /\ UNCHANGED <<V1, V8, V10>>

A7 ==
    /\ V7 = SPLIT_ROOT_INNER
    /\ LET oldRoot == V9
           pivot == LowerBiasedMedian(V5[oldRoot])
           leftKeys == {k \in V5[oldRoot] : k < pivot}
           rightKeys == {k \in V5[oldRoot] : k > pivot}
           pivotChild == V2[oldRoot][pivot]
       IN /\ Cardinality(FreeNodes) >= 3
          /\ \E newRoot, newRight \in FreeNodes :
              /\ newRoot # newRight
              /\ V4' = [V4 EXCEPT ![newRoot] = "inner", ![newRight] = "inner"]
              /\ V5' = [V5 EXCEPT ![oldRoot] = leftKeys, ![newRight] = rightKeys, ![newRoot] = {pivot}]
              /\ V2' = [V2 EXCEPT ![oldRoot] = [k \in Keys |-> IF k \in leftKeys THEN V2[oldRoot][k] ELSE O17],
                                  ![newRight] = [k \in Keys |-> IF k \in rightKeys THEN V2[oldRoot][k] ELSE O17],
                                  ![newRoot] = [k \in Keys |-> IF k = pivot THEN oldRoot ELSE O17]]
              /\ V6' = [V6 EXCEPT ![oldRoot] = pivotChild, ![newRight] = V6[oldRoot], ![newRoot] = newRight]
              /\ V9' = newRoot
              /\ V11' = <<V11[1]>>
              /\ V7' = WHICH_TO_SPLIT
              /\ UNCHANGED <<V12, V3, V1, V8, V10>>

Next ==
    \/ \E key \in Keys : A3(key)
    \/ A4
    \/ \E key \in Keys, val \in Vals : A5(key, val)
    \/ \E key \in Keys, val \in Vals : A10(key, val)
    \/ A9
    \/ A2
    \/ A11
    \/ A1
    \/ A6
    \/ A8
    \/ A7

Spec == Init /\ [][Next]_vars /\ WF_vars(\E key \in Keys : A3(key))

O5 == \A n \in NodeIds : V4[n] = "inner" => V6[n] # O17

O7 == \A n \in NodeIds : V4[n] = "leaf" => V6[n] = O17

O12 == \A n1, n2 \in NodeIds :
    (n1 # n2 /\ V4[n1] = "leaf" /\ V4[n2] = "leaf") => V5[n1] \cap V5[n2] = {}

O14 == \E n \in NodeIds : IsFree(n)

O10 == \A n \in NodeIds :
    V4[n] = "inner" =>
        (/\ \A k \in V5[n] :
              LET c == V2[n][k] IN
              /\ \A k2 \in SubtreeKeys(c) : k2 < k
              /\ \A k3 \in V5[n] \ {k} : (k3 < k) => (\A k2 \in SubtreeKeys(c) : k2 > k3)
         /\ (V6[n] # O17 =>
              \A k2 \in SubtreeKeys(V6[n]) : \A k \in V5[n] : k2 > k))

O23 == \A n \in NodeIds :
    /\ V5[n] \subseteq Keys
    /\ (V4[n] = "leaf" =>
          (/\ \A k \in Keys : (k \in V5[n] => V12[n][k] \in Vals) /\ (k \notin V5[n] => V12[n][k] = O17)
           /\ \A k \in Keys : V2[n][k] = O17
           /\ V6[n] = O17))
    /\ (V4[n] = "inner" =>
          (/\ \A k \in Keys : (k \in V5[n] => V2[n][k] \in NodeIds) /\ (k \notin V5[n] => V2[n][k] = O17)
           /\ \A k \in Keys : V12[n][k] = O17
           /\ V6[n] \in NodeIds))

O22 == [k \in Keys |-> LET leaf == FindLeaf(k) IN IF k \in V5[leaf] THEN V12[leaf][k] ELSE O15]

=============================================================================
