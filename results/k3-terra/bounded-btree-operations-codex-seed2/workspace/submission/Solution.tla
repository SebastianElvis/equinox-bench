---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Vals, MaxKey, MaxNode, MaxOccupancy,
          READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
          ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
          SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF,
          NIL, MISSING

VARIABLES V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10

vars == <<V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10>>

\* O3 is the finite set of node identifiers.
O3 == 1..MaxNode

\* O6 is the finite set of keys.
O6 == 1..MaxKey

\* O17 marks an absent link, key, value, or request field.
O17 == NIL

\* O15 is the result of a get for an absent key.
O15 == MISSING

\* The result values are kept as operators so that all result writes agree.
O11 == "ok"
O18 == "error"

\* Node kinds are model values.
O13 == {"leaf", "inner"}

O1(node) == V4[node] = "leaf"

\* Route a key through one inner node.
O2(node, key) ==
    LET greater == {separator \in V5[node] : key < separator} IN
        IF greater = {}
        THEN V6[node]
        ELSE V2[node][Min(greater)]

\* O8 gives all direct parents of a node.  A well-formed tree has at most one.
O8(node) ==
    {parent \in O3 :
        /\ V4[parent] = "inner"
        /\ (node = V6[parent]
            \/ \E separator \in V5[parent] :
                   V2[parent][separator] = node)}

O9(node) ==
    IF O8(node) = {}
    THEN O17
    ELSE CHOOSE parent \in O8(node) : TRUE

\* O12 is the set of leaf nodes.  An empty leaf is a free node.
O12 == {node \in O3 : O1(node)}

O14 == {node \in O12 : V5[node] = {}}

\* O16 returns the last item of a worklist.
O16(xs) == IF Len(xs) = 0 THEN O17 ELSE xs[Len(xs)]

\* O20 gives the one-based lower median rank.
O20(n) == (n + 1) \div 2

\* O21 returns the lower median of a nonempty finite key set.
O21(keys) ==
    CHOOSE key \in keys :
        Cardinality({smaller \in keys : smaller < key}) = O20(Cardinality(keys)) - 1

RECURSIVE O4(_, _), O19(_)

\* O4 finds the leaf that receives a key.
O4(node, key) ==
    IF O1(node)
    THEN node
    ELSE O4(O2(node, key), key)

\* O19 gives all leaf keys below a node.  It is used only on tree nodes.
O19(node) ==
    IF O1(node)
    THEN V5[node]
    ELSE UNION {O19(child) :
                    child \in (({V2[node][separator] : separator \in V5[node]}
                                \cup {V6[node]}) \cap O3)}

\* O5 checks that no two leaves own the same key.
O5 ==
    \A left \in O12 :
        \A right \in O12 :
            left # right => V5[left] \cap V5[right] = {}

\* O7 checks link shape and the key ranges of inner-node children.
O7 ==
    /\ \A node \in O3 :
        IF O1(node)
        THEN /\ V6[node] = O17
             /\ \A key \in O6 : V2[node][key] = O17
             /\ \A key \in O6 \ V5[node] : V12[node][key] = O17
        ELSE /\ V6[node] \in O3
             /\ \A key \in V5[node] : V2[node][key] \in O3
             /\ \A key \in O6 \ V5[node] : V2[node][key] = O17
             /\ \A key \in O6 : V12[node][key] = O17
    /\ \A node \in O3 :
        V4[node] = "inner" =>
          /\ \A separator \in V5[node] :
                LET lower == {other \in V5[node] : other < separator} IN
                    \A key \in O19(V2[node][separator]) :
                        /\ key < separator
                        /\ (lower = {} \/ Max(lower) <= key)
          /\ \A key \in O19(V6[node]) :
                \A separator \in V5[node] : separator <= key
    /\ O9(V9) = O17
    /\ \A node \in O3 \ {V9} :
        (V4[node] = "inner" \/ V5[node] # {}) => Cardinality(O8(node)) = 1

\* O10 says that the node pool still has a free node.
O10 == O14 # {}

\* O22 is the abstract key-value store represented by the leaves.
O22 ==
    [key \in O6 |->
        IF \E leaf \in O12 : key \in V5[leaf]
        THEN LET leaf == CHOOSE candidate \in O12 : key \in V5[candidate] IN
             V12[leaf][key]
        ELSE O15]

\* O23 checks the domains of all state variables.
O23 ==
    /\ V9 \in O3
    /\ V4 \in [O3 -> O13]
    /\ V5 \in [O3 -> SUBSET O6]
    /\ V2 \in [O3 -> [O6 -> (O3 \cup {O17})]]
    /\ V6 \in [O3 -> (O3 \cup {O17})]
    /\ V12 \in [O3 -> [O6 -> (Vals \cup {O17})]]
    /\ V3 \in O3 \cup {O17}
    /\ V11 \in Seq(O3)
    /\ V7 \in {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
                ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
                SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF}
    /\ V1 \in O6 \cup {O17}
    /\ V8 \in Vals \cup {O17}
    /\ V10 \in Vals \cup {O11, O18, O15, O17}
    /\ \A node \in O3 : Cardinality(V5[node]) <= MaxOccupancy

Init ==
    /\ V9 \in O3
    /\ V4 = [node \in O3 |-> "leaf"]
    /\ V5 = [node \in O3 |-> {}]
    /\ V2 = [node \in O3 |-> [key \in O6 |-> O17]]
    /\ V6 = [node \in O3 |-> O17]
    /\ V12 = [node \in O3 |-> [key \in O6 |-> O17]]
    /\ V3 = O17
    /\ V11 = <<>>
    /\ V7 = READY
    /\ V1 = O17
    /\ V8 = O17
    /\ V10 = O17

\* Record a get request.
A3(key) ==
    /\ V7 = READY
    /\ key \in O6
    /\ V7' = GET_VALUE
    /\ V1' = key
    /\ V8' = O17
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

\* Complete a get request.
A4 ==
    /\ V7 = GET_VALUE
    /\ V1 \in O6
    /\ LET leaf == O4(V9, V1) IN
       /\ V3' = leaf
       /\ V10' = IF V1 \in V5[leaf] THEN V12[leaf][V1] ELSE O15
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V11, V1, V8>>

\* Record an update request and find its leaf.
A10(key, val) ==
    /\ V7 = READY
    /\ key \in O6
    /\ val \in Vals
    /\ V7' = UPDATE_LEAF
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O4(V9, key)
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

\* Complete an update request.
A9 ==
    /\ V7 = UPDATE_LEAF
    /\ V3 \in O3
    /\ O1(V3)
    /\ IF V1 \in V5[V3]
       THEN /\ V12' = [V12 EXCEPT ![V3][V1] = V8]
            /\ V10' = O11
       ELSE /\ UNCHANGED V12
            /\ V10' = O18
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V3, V11, V1, V8>>

\* Record an insert request.
A5(key, val) ==
    /\ V7 = READY
    /\ key \in O6
    /\ val \in Vals
    /\ V7' = FIND_LEAF_TO_ADD
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

\* Find the insert leaf.  A duplicate never needs a split.
A2 ==
    /\ V7 = FIND_LEAF_TO_ADD
    /\ V1 \in O6
    /\ LET leaf == O4(V9, V1) IN
       /\ V3' = leaf
       /\ IF V1 \in V5[leaf] \/ Cardinality(V5[leaf]) < MaxOccupancy
          THEN /\ V7' = ADD_TO_LEAF
               /\ V11' = <<>>
          ELSE /\ V7' = WHICH_TO_SPLIT
               /\ V11' = <<leaf>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V1, V8, V10>>

\* Extend the full-node worklist.  Select an action when it reaches space.
A11 ==
    /\ V7 = WHICH_TO_SPLIT
    /\ Len(V11) > 0
    /\ Cardinality(V5[O16(V11)]) = MaxOccupancy
    /\ LET node == O16(V11) IN
       IF node = V9
       THEN /\ V7' = IF O1(node) THEN SPLIT_ROOT_LEAF ELSE SPLIT_ROOT_INNER
            /\ UNCHANGED V11
       ELSE LET parent == O9(node) IN
            /\ parent \in O3
            /\ IF Cardinality(V5[parent]) = MaxOccupancy
               THEN /\ V11' = Append(V11, parent)
                    /\ UNCHANGED V7
               ELSE /\ V7' = IF O1(node) THEN SPLIT_LEAF ELSE SPLIT_INNER
                    /\ UNCHANGED V11
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V1, V8, V10>>

\* Add the requested key to the selected leaf.
A1 ==
    /\ V7 = ADD_TO_LEAF
    /\ V3 \in O3
    /\ O1(V3)
    /\ IF V1 \in V5[V3]
       THEN /\ UNCHANGED <<V5, V12>>
            /\ V10' = O18
       ELSE /\ Cardinality(V5[V3]) < MaxOccupancy
            /\ V5' = [V5 EXCEPT ![V3] = @ \cup {V1}]
            /\ V12' = [V12 EXCEPT ![V3][V1] = V8]
            /\ V10' = O11
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V2, V6, V3, V11, V1, V8>>

\* Split a non-root leaf.  The pending key takes part in the median choice.
A6 ==
    /\ V7 = SPLIT_LEAF
    /\ V3 \in O3
    /\ O1(V3)
    /\ Cardinality(V5[V3]) = MaxOccupancy
    /\ Len(V11) > 0
    /\ O16(V11) = V3
    /\ O9(V3) \in O3
    /\ V4[O9(V3)] = "inner"
    /\ Cardinality(V5[O9(V3)]) < MaxOccupancy
    /\ Cardinality(O14) >= 2
    /\ LET parent == O9(V3) IN
       LET sibling == CHOOSE node \in O14 : TRUE IN
       LET pivot == O21(V5[V3] \cup {V1}) IN
       LET leftKeys == {key \in V5[V3] : key < pivot} IN
       LET rightKeys == {key \in V5[V3] : pivot <= key} IN
       LET oldValues == V12[V3] IN
       LET parentLinks ==
             IF V6[parent] = V3
             THEN [V2[parent] EXCEPT ![pivot] = V3]
             ELSE LET upper == CHOOSE key \in V5[parent] :
                                      V2[parent][key] = V3 IN
                  [V2[parent] EXCEPT ![pivot] = V3, ![upper] = sibling]
       IN
       /\ V4' = [V4 EXCEPT ![sibling] = "leaf"]
       /\ V5' = [V5 EXCEPT ![V3] = leftKeys,
                            ![sibling] = rightKeys,
                            ![parent] = @ \cup {pivot}]
       /\ V2' = [V2 EXCEPT ![parent] = parentLinks,
                            ![sibling] = [key \in O6 |-> O17]]
       /\ V6' = [V6 EXCEPT ![parent] =
                            IF @ = V3 THEN sibling ELSE @,
                            ![sibling] = O17]
       /\ V12' = [V12 EXCEPT
                     ![V3] = [key \in O6 |->
                                IF key \in leftKeys THEN oldValues[key] ELSE O17],
                     ![sibling] = [key \in O6 |->
                                    IF key \in rightKeys THEN oldValues[key] ELSE O17]]
       /\ V3' = IF V1 < pivot THEN V3 ELSE sibling
    /\ V11' = SubSeq(V11, 1, Len(V11) - 1)
    /\ V7' = ADD_TO_LEAF
    /\ UNCHANGED <<V9, V1, V8, V10>>

\* Split a leaf root.  The old root becomes the left leaf.
A8 ==
    /\ V7 = SPLIT_ROOT_LEAF
    /\ V3 = V9
    /\ O1(V9)
    /\ Cardinality(V5[V9]) = MaxOccupancy
    /\ Cardinality(O14) >= 3
    /\ LET oldRoot == V9 IN
       LET newRoot == CHOOSE node \in O14 : TRUE IN
       LET rightLeaf == CHOOSE node \in O14 \ {newRoot} : TRUE IN
       LET pivot == O21(V5[oldRoot] \cup {V1}) IN
       LET leftKeys == {key \in V5[oldRoot] : key < pivot} IN
       LET rightKeys == {key \in V5[oldRoot] : pivot <= key} IN
       LET oldValues == V12[oldRoot] IN
       /\ V9' = newRoot
       /\ V4' = [V4 EXCEPT ![newRoot] = "inner",
                            ![rightLeaf] = "leaf"]
       /\ V5' = [V5 EXCEPT ![oldRoot] = leftKeys,
                            ![newRoot] = {pivot},
                            ![rightLeaf] = rightKeys]
       /\ V2' = [V2 EXCEPT
                    ![oldRoot] = [key \in O6 |-> O17],
                    ![newRoot] = [key \in O6 |->
                                  IF key = pivot THEN oldRoot ELSE O17],
                    ![rightLeaf] = [key \in O6 |-> O17]]
       /\ V6' = [V6 EXCEPT ![oldRoot] = O17,
                            ![newRoot] = rightLeaf,
                            ![rightLeaf] = O17]
       /\ V12' = [V12 EXCEPT
                     ![oldRoot] = [key \in O6 |->
                                    IF key \in leftKeys THEN oldValues[key] ELSE O17],
                     ![newRoot] = [key \in O6 |-> O17],
                     ![rightLeaf] = [key \in O6 |->
                                    IF key \in rightKeys THEN oldValues[key] ELSE O17]]
       /\ V3' = IF V1 < pivot THEN oldRoot ELSE rightLeaf
    /\ V11' = <<>>
    /\ V7' = ADD_TO_LEAF
    /\ UNCHANGED <<V1, V8, V10>>

\* Split a full inner root.  There is no ordinary inner-node split action.
A7 ==
    /\ V7 = SPLIT_ROOT_INNER
    /\ V9 \in O3
    /\ V4[V9] = "inner"
    /\ Cardinality(V5[V9]) = MaxOccupancy
    /\ Len(V11) > 0
    /\ O16(V11) = V9
    /\ Cardinality(O14) >= 3
    /\ LET oldRoot == V9 IN
       LET newRoot == CHOOSE node \in O14 : TRUE IN
       LET rightInner == CHOOSE node \in O14 \ {newRoot} : TRUE IN
       LET pivot == O21(V5[oldRoot]) IN
       LET leftKeys == {key \in V5[oldRoot] : key < pivot} IN
       LET rightKeys == {key \in V5[oldRoot] : pivot < key} IN
       LET oldLinks == V2[oldRoot] IN
       LET oldRightmost == V6[oldRoot] IN
       /\ V9' = newRoot
       /\ V4' = [V4 EXCEPT ![newRoot] = "inner",
                            ![rightInner] = "inner"]
       /\ V5' = [V5 EXCEPT ![oldRoot] = leftKeys,
                            ![newRoot] = {pivot},
                            ![rightInner] = rightKeys]
       /\ V2' = [V2 EXCEPT
                    ![oldRoot] = [key \in O6 |->
                                  IF key \in leftKeys THEN oldLinks[key] ELSE O17],
                    ![newRoot] = [key \in O6 |->
                                  IF key = pivot THEN oldRoot ELSE O17],
                    ![rightInner] = [key \in O6 |->
                                    IF key \in rightKeys THEN oldLinks[key] ELSE O17]]
       /\ V6' = [V6 EXCEPT ![oldRoot] = oldLinks[pivot],
                            ![newRoot] = rightInner,
                            ![rightInner] = oldRightmost]
       /\ V12' = [V12 EXCEPT ![newRoot] = [key \in O6 |-> O17],
                                ![rightInner] = [key \in O6 |-> O17]]
    /\ V11' = SubSeq(V11, 1, Len(V11) - 1)
    /\ V7' = WHICH_TO_SPLIT
    /\ UNCHANGED <<V3, V1, V8, V10>>

Next ==
    \/ \E key \in O6 : A3(key)
    \/ A4
    \/ \E key \in O6 : \E val \in Vals : A5(key, val)
    \/ \E key \in O6 : \E val \in Vals : A10(key, val)
    \/ A9
    \/ A2
    \/ A11
    \/ A1
    \/ A6
    \/ A8
    \/ A7

Spec ==
    Init
    /\ [][Next]_vars
    /\ WF_V7(\E key \in O6 : A3(key))

=============================================================================
