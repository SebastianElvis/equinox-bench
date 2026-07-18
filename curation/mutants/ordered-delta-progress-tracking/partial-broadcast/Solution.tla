------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, Sequences, FiniteSets, TLC

CONSTANTS Node, InitialLow

ASSUME /\ Node # {}
       /\ InitialLow \in Nat \ {0}

Stage == {"low", "high"}
Vec == [Stage -> Int]
Zero == [s \in Stage |-> 0]

VecAdd(a, b) == [s \in Stage |-> a[s] + b[s]]

RECURSIVE SumSeq(_)
SumSeq(q) ==
  IF q = <<>> THEN Zero
  ELSE VecAdd(Head(q), SumSeq(Tail(q)))

RECURSIVE SumNodeVec(_, _)
SumNodeVec(nodes, f) ==
  IF nodes = {} THEN Zero
  ELSE
    LET n == CHOOSE x \in nodes : TRUE
    IN VecAdd(f[n], SumNodeVec(nodes \ {n}, f))

VARIABLES tokens, pending, pipe, estimate, used

vars == <<tokens, pending, pipe, estimate, used>>

InitialVec == [s \in Stage |-> IF s = "low" THEN InitialLow ELSE 0]

Incoming(dst) ==
  SumNodeVec(Node,
    [src \in Node |-> VecAdd(pending[src], SumSeq(pipe[src][dst]))])

NoPending == \A n \in Node : pending[n] = Zero
NoMessages == \A src, dst \in Node : pipe[src][dst] = <<>>
NoExecution == used = Node \/ tokens["low"] = 0

Init ==
  /\ tokens = InitialVec
  /\ pending = [n \in Node |-> Zero]
  /\ pipe = [src \in Node |-> [dst \in Node |-> <<>>]]
  /\ estimate = [n \in Node |-> InitialVec]
  /\ used = {}

Execute(n) ==
  /\ n \in Node
  /\ n \notin used
  /\ tokens["low"] > 0
  /\ tokens' = [tokens EXCEPT !["low"] = @ - 1, !["high"] = @ + 1]
  /\ pending' =
       [pending EXCEPT
          ![n]["low"] = @ - 1,
          ![n]["high"] = @ + 1]
  /\ used' = used \cup {n}
  /\ UNCHANGED <<pipe, estimate>>

AnnounceGain(n) ==
  /\ n \in Node
  /\ pending[n]["high"] > 0
  /\ LET delta == [s \in Stage |-> IF s = "high" THEN pending[n]["high"] ELSE 0]
     IN pipe' =
          [src \in Node |->
            IF src = n
              THEN [dst \in Node |-> IF dst = n THEN Append(pipe[src][dst], delta) ELSE pipe[src][dst]]
              ELSE pipe[src]]
  /\ pending' = [pending EXCEPT ![n]["high"] = 0]
  /\ UNCHANGED <<tokens, estimate, used>>

AnnounceLoss(n) ==
  /\ n \in Node
  /\ pending[n]["high"] = 0
  /\ pending[n]["low"] < 0
  /\ LET delta == [s \in Stage |-> IF s = "low" THEN pending[n]["low"] ELSE 0]
     IN pipe' =
          [src \in Node |->
            IF src = n
              THEN [dst \in Node |-> IF dst = n THEN Append(pipe[src][dst], delta) ELSE pipe[src][dst]]
              ELSE pipe[src]]
  /\ pending' = [pending EXCEPT ![n]["low"] = 0]
  /\ UNCHANGED <<tokens, estimate, used>>

Deliver(src, dst) ==
  /\ src \in Node
  /\ dst \in Node
  /\ pipe[src][dst] # <<>>
  /\ LET delta == Head(pipe[src][dst])
     IN estimate' = [estimate EXCEPT ![dst] = VecAdd(@, delta)]
  /\ pipe' = [pipe EXCEPT ![src][dst] = Tail(@)]
  /\ UNCHANGED <<tokens, pending, used>>

NodeStep(n) == Execute(n) \/ AnnounceGain(n) \/ AnnounceLoss(n)

Next ==
  \/ \E n \in Node : NodeStep(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

TypeOK ==
  /\ tokens \in [Stage -> Nat]
  /\ pending \in [Node -> Vec]
  /\ pipe \in [Node -> [Node -> Seq(Vec)]]
  /\ estimate \in [Node -> Vec]
  /\ used \in SUBSET Node

Accounting ==
  \A dst \in Node : tokens = VecAdd(estimate[dst], Incoming(dst))

Safety ==
  /\ TypeOK
  /\ tokens["low"] + tokens["high"] = InitialLow
  /\ Accounting
  /\ \A dst \in Node : estimate[dst]["low"] = 0 => tokens["low"] = 0
  /\ \A n \in used : pending[n]["low"] <= 0
  /\ \A n \in Node : pending[n]["high"] >= 0

StateConstraint == TRUE

Fairness ==
  /\ \A n \in Node :
       /\ WF_vars(Execute(n))
       /\ WF_vars(AnnounceGain(n))
       /\ WF_vars(AnnounceLoss(n))
  /\ \A src, dst \in Node : WF_vars(Deliver(src, dst))

Spec == Init /\ [][Next]_vars /\ Fairness

Drained == NoExecution /\ NoPending /\ NoMessages
Liveness == <>Drained

Symmetry == Permutations(Node)

=============================================================================
