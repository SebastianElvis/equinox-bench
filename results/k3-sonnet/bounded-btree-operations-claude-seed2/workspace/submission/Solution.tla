---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Vals, MaxKey, MaxNode, MaxOccupancy,
          READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT, ADD_TO_LEAF,
          SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER,
          UPDATE_LEAF

VARIABLES V9, V4, V5, V2, V6, V12, V3, V11, V7, V1, V8, V10

ASSUME Cardinality({READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
                     ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF,
                     SPLIT_ROOT_INNER, UPDATE_LEAF}) = 10
ASSUME MaxKey \in Nat \ {0} /\ MaxNode \in Nat \ {0} /\ MaxOccupancy \in Nat \ {0}
ASSUME "MISSING" \notin Vals

vars == <<V9, V4, V5, V2, V6, V12, V3, V11, V7, V1, V8, V10>>

\* Absent sentinels: O17 is an id not usable as a node or key, O15 is a
\* value not usable as a stored value or textual result.
O17 == 0
O15 == "MISSING"

O3 == 1..MaxNode      \* node ids
O6 == 1..MaxKey        \* keys

O13 == {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT, ADD_TO_LEAF,
        SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER,
        UPDATE_LEAF}

O1(node) == V4[node] = "Leaf"
O19(node) == Cardinality(V5[node])
O8(node) == O19(node) >= MaxOccupancy
O9(node) == O19(node) < MaxOccupancy

O20(n) == CHOOSE x \in n : \A y \in n : x <= y

\* One-hop child routing: the child under the least separator strictly
\* greater than key, or the rightmost child when none exists.
O4(node, key) ==
  LET gt == {k \in V5[node] : k > key} IN
  IF gt = {} THEN V6[node] ELSE V2[node][O20(gt)]

RECURSIVE O2(_, _)
O2(node, key) == IF O1(node) THEN node ELSE O2(O4(node, key), key)

\* Lower-biased median pivot of a nonempty key set.
O21(keys) ==
  LET n == Cardinality(keys)
      leftSize == (n + 1) \div 2
  IN CHOOSE x \in keys : Cardinality({y \in keys : y < x}) = leftSize

\* Extends a bottom-up worklist while ancestors are full, stopping at the
\* root or at the first ancestor that still has room.
RECURSIVE O16(_)
O16(xs) ==
  LET top == xs[Len(xs)] IN
  IF top = V9 THEN xs
  ELSE LET p == CHOOSE q \in O3 :
                  V4[q] = "Inner" /\ (V6[q] = top \/ \E k \in V5[q] : V2[q][k] = top)
       IN IF O8(p) THEN O16(Append(xs, p)) ELSE xs

Init ==
  /\ V9 = O20(O3)
  /\ V4 = [n \in O3 |-> "Leaf"]
  /\ V5 = [n \in O3 |-> {}]
  /\ V2 = [n \in O3 |-> [k \in O6 |-> O17]]
  /\ V6 = [n \in O3 |-> O17]
  /\ V12 = [n \in O3 |-> [k \in O6 |-> O15]]
  /\ V3 = O17
  /\ V11 = <<>>
  /\ V7 = READY
  /\ V1 = O17
  /\ V8 = O15
  /\ V10 = O15

A3(key) ==
  /\ V7 = READY
  /\ key \in O6
  /\ V1' = key
  /\ V7' = GET_VALUE
  /\ V10' = O15
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V11, V8>>

A4 ==
  /\ V7 = GET_VALUE
  /\ V10' = V12[O2(V9, V1)][V1]
  /\ V7' = READY
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V11, V1, V8>>

A5(key, val) ==
  /\ V7 = READY
  /\ key \in O6
  /\ val \in Vals
  /\ V1' = key
  /\ V8' = val
  /\ V7' = FIND_LEAF_TO_ADD
  /\ V10' = O15
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V11>>

A10(key, val) ==
  /\ V7 = READY
  /\ key \in O6
  /\ val \in Vals
  /\ V1' = key
  /\ V8' = val
  /\ V3' = O2(V9, key)
  /\ V7' = UPDATE_LEAF
  /\ V10' = O15
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V11>>

A9 ==
  /\ V7 = UPDATE_LEAF
  /\ IF V1 \in V5[V3]
       THEN /\ V10' = "ok"
            /\ V12' = [V12 EXCEPT ![V3] = [V12[V3] EXCEPT ![V1] = V8]]
       ELSE /\ V10' = "error"
            /\ V12' = V12
  /\ V7' = READY
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V3, V11, V1, V8>>

A2 ==
  /\ V7 = FIND_LEAF_TO_ADD
  /\ LET leaf == O2(V9, V1) IN
       /\ V3' = leaf
       /\ IF O9(leaf)
            THEN /\ V7' = ADD_TO_LEAF
                 /\ V11' = V11
            ELSE /\ V7' = WHICH_TO_SPLIT
                 /\ V11' = <<leaf>>
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V1, V8, V10>>

A11 ==
  /\ V7 = WHICH_TO_SPLIT
  /\ LET newWL == O16(V11)
         top == newWL[Len(newWL)]
     IN /\ V11' = newWL
        /\ V7' = IF top = V9
                   THEN IF Len(newWL) = 1 THEN SPLIT_ROOT_LEAF ELSE SPLIT_ROOT_INNER
                   ELSE IF Len(newWL) = 1 THEN SPLIT_LEAF ELSE SPLIT_INNER
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V1, V8, V10>>

A1 ==
  /\ V7 = ADD_TO_LEAF
  /\ IF V1 \in V5[V3]
       THEN /\ V10' = "error"
            /\ V5' = V5
            /\ V12' = V12
       ELSE /\ V10' = "ok"
            /\ V5' = [V5 EXCEPT ![V3] = V5[V3] \cup {V1}]
            /\ V12' = [V12 EXCEPT ![V3] = [V12[V3] EXCEPT ![V1] = V8]]
  /\ V7' = READY
  /\ UNCHANGED <<V9, V4, V2, V6, V3, V11, V1, V8>>

\* Splits a full leaf that has an immediate parent with room for one more
\* separator; also used after A7 has grown a full root inner ancestor.
A6 ==
  /\ V7 = SPLIT_LEAF
  /\ LET leaf == V3
         pivot == O21(V5[leaf])
         rightKeys == {k \in V5[leaf] : k >= pivot}
         leftKeys == V5[leaf] \ rightKeys
         free == {n \in O3 : V4[n] = "Leaf" /\ V5[n] = {}}
         p == CHOOSE q \in O3 :
                V4[q] = "Inner" /\ (V6[q] = leaf \/ \E k \in V5[q] : V2[q][k] = leaf)
         wasRightmost == V6[p] = leaf
         newNode == O20(free)
     IN /\ Cardinality(free) >= 2
        /\ V5' = [V5 EXCEPT ![leaf] = leftKeys, ![newNode] = rightKeys,
                             ![p] = V5[p] \cup {pivot}]
        /\ V12' = [V12 EXCEPT
                     ![leaf] = [k \in O6 |-> IF k \in rightKeys THEN O15 ELSE V12[leaf][k]],
                     ![newNode] = [k \in O6 |-> IF k \in rightKeys THEN V12[leaf][k] ELSE O15]]
        /\ V2' = [V2 EXCEPT ![p] =
                    IF wasRightmost
                      THEN [V2[p] EXCEPT ![pivot] = leaf]
                      ELSE [[V2[p] EXCEPT ![pivot] = leaf]
                              EXCEPT ![CHOOSE s \in V5[p] : V2[p][s] = leaf] = newNode]]
        /\ V6' = IF wasRightmost THEN [V6 EXCEPT ![p] = newNode] ELSE V6
        /\ V3' = IF V1 >= pivot THEN newNode ELSE leaf
        /\ V7' = ADD_TO_LEAF
  /\ UNCHANGED <<V9, V4, V11, V1, V8, V10>>

\* Splits a full leaf-root into a new inner root with two leaf children.
A8 ==
  /\ V7 = SPLIT_ROOT_LEAF
  /\ LET leaf == V3
         pivot == O21(V5[leaf])
         rightKeys == {k \in V5[leaf] : k >= pivot}
         leftKeys == V5[leaf] \ rightKeys
         free == {n \in O3 : V4[n] = "Leaf" /\ V5[n] = {}}
         newRightLeaf == O20(free)
         newRoot == O20(free \ {newRightLeaf})
     IN /\ Cardinality(free) >= 2
        /\ V4' = [V4 EXCEPT ![newRoot] = "Inner"]
        /\ V5' = [V5 EXCEPT ![leaf] = leftKeys, ![newRightLeaf] = rightKeys,
                             ![newRoot] = {pivot}]
        /\ V2' = [V2 EXCEPT ![newRoot] = [k \in O6 |-> IF k = pivot THEN leaf ELSE O17]]
        /\ V6' = [V6 EXCEPT ![newRoot] = newRightLeaf]
        /\ V12' = [V12 EXCEPT
                     ![leaf] = [k \in O6 |-> IF k \in rightKeys THEN O15 ELSE V12[leaf][k]],
                     ![newRightLeaf] = [k \in O6 |-> IF k \in rightKeys THEN V12[leaf][k] ELSE O15]]
        /\ V9' = newRoot
        /\ V3' = IF V1 >= pivot THEN newRightLeaf ELSE leaf
        /\ V7' = ADD_TO_LEAF
  /\ UNCHANGED <<V11, V1, V8, V10>>

\* Grows a full inner root: promotes its pivot separator into a new root
\* and divides the remaining separators (with their children) below and
\* above it. The leaf itself is split afterwards by A6.
A7 ==
  /\ V7 = SPLIT_ROOT_INNER
  /\ LET oldRoot == V9
         pivot == O21(V5[oldRoot])
         belowKeys == {k \in V5[oldRoot] : k < pivot}
         aboveKeys == {k \in V5[oldRoot] : k > pivot}
         free == {n \in O3 : V4[n] = "Leaf" /\ V5[n] = {}}
         rightNode == O20(free)
         newRoot == O20(free \ {rightNode})
     IN /\ Cardinality(free) >= 2
        /\ V4' = [V4 EXCEPT ![rightNode] = "Inner", ![newRoot] = "Inner"]
        /\ V5' = [V5 EXCEPT ![oldRoot] = belowKeys, ![rightNode] = aboveKeys,
                             ![newRoot] = {pivot}]
        /\ V2' = [V2 EXCEPT
                    ![oldRoot] = [k \in O6 |-> IF k \in belowKeys THEN V2[oldRoot][k] ELSE O17],
                    ![rightNode] = [k \in O6 |-> IF k \in aboveKeys THEN V2[oldRoot][k] ELSE O17],
                    ![newRoot] = [k \in O6 |-> IF k = pivot THEN oldRoot ELSE O17]]
        /\ V6' = [V6 EXCEPT ![oldRoot] = V2[oldRoot][pivot], ![rightNode] = V6[oldRoot],
                             ![newRoot] = rightNode]
        /\ V9' = newRoot
        /\ V7' = SPLIT_LEAF
  /\ UNCHANGED <<V12, V3, V11, V1, V8, V10>>

Next ==
  \/ \E key \in O6 : A3(key)
  \/ A4
  \/ \E key \in O6, val \in Vals : A5(key, val)
  \/ \E key \in O6, val \in Vals : A10(key, val)
  \/ A9
  \/ A2
  \/ A11
  \/ A1
  \/ A6
  \/ A8
  \/ A7

Spec == Init /\ [][Next]_vars /\ WF_vars(\E key \in O6 : A3(key))

O18 ==
  /\ V9 \in O3
  /\ V4 \in [O3 -> {"Leaf", "Inner"}]
  /\ V5 \in [O3 -> SUBSET O6]
  /\ V2 \in [O3 -> [O6 -> O3 \cup {O17}]]
  /\ V6 \in [O3 -> O3 \cup {O17}]
  /\ V12 \in [O3 -> [O6 -> Vals \cup {O15}]]
  /\ V3 \in O3 \cup {O17}
  /\ V11 \in Seq(O3)
  /\ V7 \in O13
  /\ V1 \in O6 \cup {O17}
  /\ V8 \in Vals \cup {O15}
  /\ V10 \in Vals \cup {"ok", "error", O15}

\* Domain consistency between each node's key set and its stored maps.
O23 ==
  \A n \in O3 :
    /\ (V4[n] = "Leaf" => V5[n] = {k \in O6 : V12[n][k] # O15})
    /\ (V4[n] = "Inner" => V5[n] = {k \in O6 : V2[n][k] # O17})

\* Projection of leaf contents to the abstract key-value-store view.
O22 ==
  [k \in O6 |->
     LET ns == {n \in O3 : V4[n] = "Leaf" /\ k \in V5[n]} IN
     IF ns = {} THEN O15 ELSE V12[CHOOSE n \in ns : TRUE][k]]

O5 == \A n \in O3 : V4[n] = "Inner" => V6[n] # O17
O7 == \A n \in O3 : V4[n] = "Leaf" => V6[n] = O17

O10 ==
  \A n \in O3 :
    V4[n] = "Inner" =>
      /\ \A k \in V5[n] :
           LET c == V2[n][k] IN
           /\ \A kc \in V5[c] : kc < k
           /\ \A kc \in V5[c] : \A k2 \in V5[n] : k2 < k => kc >= k2
      /\ \A kc \in V5[V6[n]] : \A k \in V5[n] : kc >= k

O11 ==
  \A n1, n2 \in O3 :
    (n1 # n2 /\ V4[n1] = "Leaf" /\ V4[n2] = "Leaf") => V5[n1] \cap V5[n2] = {}

O12 == \E n \in O3 : V4[n] = "Leaf" /\ V5[n] = {}

O14 == O5 /\ O7 /\ O10 /\ O11 /\ O12

=============================================================================
