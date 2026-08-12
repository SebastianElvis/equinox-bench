------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Vals, MaxKey, MaxNode, MaxOccupancy,
          READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
          ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
          SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF,
          NIL, MISSING

VARIABLES V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10

O11 == 1..MaxKey
O18 == 1..MaxNode
O17 == NIL
O15 == MISSING

ControlStates ==
    {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
     ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
     SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF}

ASSUME /\ MaxKey \in Nat \ {0}
       /\ MaxNode \in Nat \ {0}
       /\ MaxOccupancy \in Nat \ {0}
       /\ Vals # {}
       /\ Cardinality(ControlStates) = 10
       /\ NIL # MISSING
       /\ NIL \notin Vals
       /\ MISSING \notin Vals

O3 == <<V9, V4, V5, V2, V6, V12,
        V3, V11, V7, V1, V8, V10>>

O6 == {node \in O18 : V4[node] = "leaf"}

O1(node) ==
    IF V4[node] = "leaf"
    THEN {}
    ELSE {V6[node]} \cup {V2[node][key] : key \in V5[node]}

O19(node) ==
    LET parents ==
        {parent \in O18 :
            /\ V4[parent] = "inner"
            /\ node \in O1(parent)}
    IN IF parents = {}
       THEN O17
       ELSE CHOOSE parent \in parents : TRUE

O13 ==
    {node \in O18 :
        /\ V4[node] = "leaf"
        /\ V5[node] = {}}

Least(keys) == CHOOSE key \in keys : \A other \in keys : key <= other
Greatest(keys) == CHOOSE key \in keys : \A other \in keys : other <= key

O4(node, key) ==
    LET greater == {separator \in V5[node] : key < separator}
    IN IF greater = {}
       THEN V6[node]
       ELSE V2[node][Least(greater)]

RECURSIVE O2(_, _)
O2(node, key) ==
    IF V4[node] = "leaf"
    THEN node
    ELSE O2(O4(node, key), key)

RECURSIVE SubtreeLeafKeys(_), SubtreeLeaves(_)
SubtreeLeafKeys(node) ==
    IF V4[node] = "leaf"
    THEN V5[node]
    ELSE UNION {SubtreeLeafKeys(child) : child \in O1(node)}

SubtreeLeaves(node) ==
    IF V4[node] = "leaf"
    THEN {node}
    ELSE UNION {SubtreeLeaves(child) : child \in O1(node)}

O8(node) ==
    LET keys == SubtreeLeafKeys(node)
    IN IF keys = {} THEN O17 ELSE Least(keys)

O9(node) ==
    LET keys == SubtreeLeafKeys(node)
    IN IF keys = {} THEN O17 ELSE Greatest(keys)

RECURSIVE O16(_)
O16(xs) ==
    IF xs = {}
    THEN <<>>
    ELSE LET first == Least(xs)
         IN <<first>> \o O16(xs \ {first})

O20(n) == O16(O13)[n]

O21(keys) ==
    LET ordered == O16(keys)
        index == (Cardinality(keys) + 1) \div 2
    IN ordered[index]

DropLast(xs) == [index \in 1..(Len(xs) - 1) |-> xs[index]]

NoChildMap == [key \in O11 |-> O17]
NoValueMap == [key \in O11 |-> O15]

Init ==
    /\ V9 \in O18
    /\ V4 = [node \in O18 |-> "leaf"]
    /\ V5 = [node \in O18 |-> {}]
    /\ V2 = [node \in O18 |-> NoChildMap]
    /\ V6 = [node \in O18 |-> O17]
    /\ V12 = [node \in O18 |-> NoValueMap]
    /\ V3 = O17
    /\ V11 = <<>>
    /\ V7 = READY
    /\ V1 = O17
    /\ V8 = O17
    /\ V10 = O17

A3(key) ==
    /\ V7 = READY
    /\ key \in O11
    /\ V7' = GET_VALUE
    /\ V1' = key
    /\ V8' = O17
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A4 ==
    /\ V7 = GET_VALUE
    /\ LET leaf == O2(V9, V1)
       IN /\ V10' = IF V1 \in V5[leaf]
                        THEN V12[leaf][V1]
                        ELSE O15
          /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                   V3, V11, V1, V8>>

A10(key, val) ==
    /\ V7 = READY
    /\ key \in O11
    /\ val \in Vals
    /\ V7' = UPDATE_LEAF
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O2(V9, key)
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A9 ==
    /\ V7 = UPDATE_LEAF
    /\ V12' = IF V1 \in V5[V3]
               THEN [V12 EXCEPT ![V3][V1] = V8]
               ELSE V12
    /\ V10' = IF V1 \in V5[V3] THEN "ok" ELSE "error"
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6,
                   V3, V11, V1, V8>>

A5(key, val) ==
    /\ V7 = READY
    /\ key \in O11
    /\ val \in Vals
    /\ V7' = FIND_LEAF_TO_ADD
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A2 ==
    /\ V7 = FIND_LEAF_TO_ADD
    /\ LET leaf == O2(V9, V1)
           canAdd == \/ V1 \in V5[leaf]
                     \/ Cardinality(V5[leaf]) < MaxOccupancy
       IN /\ V3' = leaf
          /\ V7' = IF canAdd
                    THEN ADD_TO_LEAF
                    ELSE WHICH_TO_SPLIT
          /\ V11' = IF canAdd
                     THEN <<>>
                     ELSE <<leaf>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                   V1, V8, V10>>

A11 ==
    /\ V7 = WHICH_TO_SPLIT
    /\ V11 # <<>>
    /\ LET current == V11[Len(V11)]
           parent == O19(current)
       IN /\ V7' =
                  IF current = V9
                  THEN IF V4[current] = "leaf"
                       THEN SPLIT_ROOT_LEAF
                       ELSE SPLIT_ROOT_INNER
                  ELSE IF Cardinality(V5[parent]) = MaxOccupancy
                       THEN WHICH_TO_SPLIT
                       ELSE IF V4[current] = "leaf"
                            THEN SPLIT_LEAF
                            ELSE SPLIT_INNER
          /\ V11' =
                  IF current # V9
                     /\ Cardinality(V5[parent]) = MaxOccupancy
                  THEN Append(V11, parent)
                  ELSE V11
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                   V3, V1, V8, V10>>

A8 ==
    /\ V7 = SPLIT_ROOT_LEAF
    /\ Cardinality(O13) >= 3
    /\ LET oldRoot == V9
           newRoot == O20(1)
           right == O20(2)
           pivot == O21(V5[oldRoot] \cup {V1})
           leftKeys == {key \in V5[oldRoot] : key < pivot}
           rightKeys == {key \in V5[oldRoot] : pivot <= key}
       IN /\ V4' = [V4 EXCEPT
                        ![newRoot] = "inner",
                        ![right] = "leaf"]
          /\ V5' = [V5 EXCEPT
                        ![newRoot] = {pivot},
                        ![oldRoot] = leftKeys,
                        ![right] = rightKeys]
          /\ V2' = [V2 EXCEPT
                        ![newRoot] = [key \in O11 |->
                                         IF key = pivot
                                         THEN oldRoot
                                         ELSE O17],
                        ![oldRoot] = NoChildMap,
                        ![right] = NoChildMap]
          /\ V6' = [V6 EXCEPT
                        ![newRoot] = right,
                        ![oldRoot] = O17,
                        ![right] = O17]
          /\ V12' = [V12 EXCEPT
                         ![newRoot] = NoValueMap,
                         ![oldRoot] = [key \in O11 |->
                                          IF key \in leftKeys
                                          THEN V12[oldRoot][key]
                                          ELSE O15],
                         ![right] = [key \in O11 |->
                                        IF key \in rightKeys
                                        THEN V12[oldRoot][key]
                                        ELSE O15]]
          /\ V3' = IF V1 < pivot THEN oldRoot ELSE right
          /\ V9' = newRoot
    /\ V7' = ADD_TO_LEAF
    /\ V11' = <<>>
    /\ UNCHANGED <<V1, V8, V10>>

A7 ==
    /\ V7 = SPLIT_ROOT_INNER
    /\ Cardinality(O13) >= 3
    /\ LET oldRoot == V9
           newRoot == O20(1)
           right == O20(2)
           pivot == O21(V5[oldRoot])
           leftKeys == {key \in V5[oldRoot] : key < pivot}
           rightKeys == {key \in V5[oldRoot] : pivot < key}
       IN /\ V4' = [V4 EXCEPT
                        ![newRoot] = "inner",
                        ![right] = "inner"]
          /\ V5' = [V5 EXCEPT
                        ![newRoot] = {pivot},
                        ![oldRoot] = leftKeys,
                        ![right] = rightKeys]
          /\ V2' = [V2 EXCEPT
                        ![newRoot] = [key \in O11 |->
                                         IF key = pivot
                                         THEN oldRoot
                                         ELSE O17],
                        ![oldRoot] = [key \in O11 |->
                                         IF key \in leftKeys
                                         THEN V2[oldRoot][key]
                                         ELSE O17],
                        ![right] = [key \in O11 |->
                                       IF key \in rightKeys
                                       THEN V2[oldRoot][key]
                                       ELSE O17]]
          /\ V6' = [V6 EXCEPT
                        ![newRoot] = right,
                        ![oldRoot] = V2[oldRoot][pivot],
                        ![right] = V6[oldRoot]]
          /\ V12' = [V12 EXCEPT
                         ![newRoot] = NoValueMap,
                         ![oldRoot] = NoValueMap,
                         ![right] = NoValueMap]
          /\ V9' = newRoot
    /\ V7' = WHICH_TO_SPLIT
    /\ V11' = DropLast(V11)
    /\ UNCHANGED <<V3, V1, V8, V10>>

A6 ==
    /\ V7 = SPLIT_LEAF
    /\ Cardinality(O13) >= 2
    /\ LET leaf == V11[Len(V11)]
           parent == O19(leaf)
           right == O20(1)
           pivot == O21(V5[leaf] \cup {V1})
           leftKeys == {key \in V5[leaf] : key < pivot}
           rightKeys == {key \in V5[leaf] : pivot <= key}
           wasRightmost == V6[parent] = leaf
           nextSeparator ==
               IF wasRightmost
               THEN O17
               ELSE CHOOSE key \in V5[parent] : V2[parent][key] = leaf
       IN /\ V4' = [V4 EXCEPT ![right] = "leaf"]
          /\ V5' = [V5 EXCEPT
                        ![parent] = @ \cup {pivot},
                        ![leaf] = leftKeys,
                        ![right] = rightKeys]
          /\ V2' = [V2 EXCEPT
                        ![parent] = [key \in O11 |->
                            IF key = pivot
                            THEN leaf
                            ELSE IF ~wasRightmost /\ key = nextSeparator
                                 THEN right
                                 ELSE V2[parent][key]],
                        ![leaf] = NoChildMap,
                        ![right] = NoChildMap]
          /\ V6' = [V6 EXCEPT
                        ![parent] = IF wasRightmost THEN right ELSE @,
                        ![leaf] = O17,
                        ![right] = O17]
          /\ V12' = [V12 EXCEPT
                         ![leaf] = [key \in O11 |->
                                       IF key \in leftKeys
                                       THEN V12[leaf][key]
                                       ELSE O15],
                         ![right] = [key \in O11 |->
                                        IF key \in rightKeys
                                        THEN V12[leaf][key]
                                        ELSE O15]]
          /\ V3' = IF V1 < pivot THEN leaf ELSE right
    /\ V7' = ADD_TO_LEAF
    /\ V11' = DropLast(V11)
    /\ UNCHANGED <<V9, V1, V8, V10>>

A1 ==
    /\ V7 = ADD_TO_LEAF
    /\ V5' = IF V1 \in V5[V3]
              THEN V5
              ELSE [V5 EXCEPT ![V3] = @ \cup {V1}]
    /\ V12' = IF V1 \in V5[V3]
               THEN V12
               ELSE [V12 EXCEPT ![V3][V1] = V8]
    /\ V10' = IF V1 \in V5[V3] THEN "error" ELSE "ok"
    /\ V7' = READY
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V2, V6, V3, V1, V8>>

Next ==
    \/ \E key \in O11 : A3(key)
    \/ A4
    \/ \E key \in O11, val \in Vals : A5(key, val)
    \/ A2
    \/ A11
    \/ A8
    \/ A7
    \/ A6
    \/ A1
    \/ \E key \in O11, val \in Vals : A10(key, val)
    \/ A9

Spec ==
    /\ Init
    /\ [][Next]_O3
    /\ WF_V7(\E key \in O11 : A3(key))

O23 ==
    /\ V9 \in O18
    /\ V4 \in [O18 -> {"leaf", "inner"}]
    /\ V5 \in [O18 -> SUBSET O11]
    /\ V2 \in [O18 -> [O11 -> O18 \cup {O17}]]
    /\ V6 \in [O18 -> O18 \cup {O17}]
    /\ V12 \in [O18 -> [O11 -> Vals \cup {O15}]]
    /\ V3 \in O18 \cup {O17}
    /\ V11 \in Seq(O18)
    /\ V7 \in ControlStates
    /\ V1 \in O11 \cup {O17}
    /\ V8 \in Vals \cup {O17}
    /\ V10 \in Vals \cup {O15, O17, "ok", "error"}
    /\ \A node \in O18 : Cardinality(V5[node]) <= MaxOccupancy

O22 ==
    /\ \A node \in O6, key \in O11 :
          (key \in V5[node]) <=> (V12[node][key] \in Vals)
    /\ \A node \in O18 \ O6, key \in O11 :
          V12[node][key] = O15

O7 ==
    \A node \in O18 \ O6 :
        /\ V6[node] \in O18
        /\ \A key \in V5[node] : V2[node][key] \in O18
        /\ \A key \in O11 \ V5[node] : V2[node][key] = O17

O10 ==
    \A node \in O6 :
        /\ V6[node] = O17
        /\ \A key \in O11 : V2[node][key] = O17

O14 ==
    \A node \in O18 \ O6 :
        /\ Cardinality(O1(node)) = Cardinality(V5[node]) + 1
        /\ \A leaf \in SubtreeLeaves(node) :
              \A key \in V5[leaf] : O2(node, key) = leaf

O12 ==
    \A left, right \in O6 :
        left # right => V5[left] \cap V5[right] = {}

O5 == O13 # {}

=============================================================================
