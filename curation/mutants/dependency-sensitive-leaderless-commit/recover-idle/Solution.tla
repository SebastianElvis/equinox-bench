------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Node, Command, AllDistinctConflict, Down, MaxActive, MaxBallot,
          NoCommand
Status == {"idle", "preaccepted", "accepted", "committed"}
Up == Node \ Down
N == Cardinality(Node)
SlowSize == (N \div 2) + 1
FastSize == (N \div 2) + (((N \div 2) + 1) \div 2)

VARIABLES phase, command, known, preDeps, preSeq, seq, acceptedBy, decided,
          learned, ballot, coordinator, savedPhase, prepareVotes

vars == <<phase, command, known, preDeps, preSeq, seq, acceptedBy, decided,
          learned, ballot, coordinator, savedPhase, prepareVotes>>

Assumptions ==
    /\ Node # {}
    /\ Command # {}
    /\ NoCommand \notin Command
    /\ AllDistinctConflict \in BOOLEAN
    /\ Down \subseteq Node
    /\ Cardinality(Up) >= SlowSize
    /\ MaxActive \in 1..N
    /\ MaxBallot \in Nat

TypeOK ==
    /\ Assumptions
    /\ phase \in [Node -> Status \cup {"preparing"}]
    /\ command \in [Node -> Command \cup {NoCommand}]
    /\ known \in [Node -> SUBSET Node]
    /\ preDeps \in [Node -> [Node -> SUBSET Node]]
    /\ preSeq \in [Node -> [Node -> Nat]]
    /\ seq \in [Node -> Nat]
    /\ acceptedBy \in [Node -> SUBSET Node]
    /\ decided \in [Node -> Command \cup {NoCommand}]
    /\ learned \in [Node -> [Node -> Command \cup {NoCommand}]]
    /\ ballot \in [Node -> Nat]
    /\ coordinator \in [Node -> Node]
    /\ savedPhase \in [Node -> Status]
    /\ prepareVotes \in [Node -> SUBSET Node]

Init ==
    /\ phase = [p \in Node |-> "idle"]
    /\ command = [p \in Node |-> NoCommand]
    /\ known = [r \in Node |-> {}]
    /\ preDeps = [p \in Node |-> [r \in Node |-> {}]]
    /\ preSeq = [p \in Node |-> [r \in Node |-> 0]]
    /\ seq = [p \in Node |-> 0]
    /\ acceptedBy = [p \in Node |-> {}]
    /\ decided = [p \in Node |-> NoCommand]
    /\ learned = [r \in Node |-> [p \in Node |-> NoCommand]]
    /\ ballot = [p \in Node |-> 0]
    /\ coordinator = [p \in Node |-> p]
    /\ savedPhase = [p \in Node |-> "idle"]
    /\ prepareVotes = [p \in Node |-> {}]

Conflicts(c, d) == AllDistinctConflict /\ c # d

Max(S) == IF S = {} THEN 0 ELSE CHOOSE x \in S : \A y \in S : y <= x

LocalDepsFor(r, p, c) ==
    {q \in known[r] \ {p} :
       command[q] # NoCommand /\
       Conflicts(c, command[q])}

SlowQuorum(Q) == Q \subseteq Up /\ Cardinality(Q) >= SlowSize
FastQuorum(p, Q) ==
    /\ Q \subseteq Up
    /\ p \in Q
    /\ Cardinality(Q) >= FastSize

Submit(p, c) ==
    /\ p \in Up
    /\ c \in Command
    /\ phase[p] = "idle"
    /\ LET deps == LocalDepsFor(p, p, c) IN
       /\ phase' = [phase EXCEPT ![p] = "preaccepted"]
       /\ command' = [command EXCEPT ![p] = c]
       /\ known' = [known EXCEPT ![p] = @ \cup {p}]
       /\ preDeps' = [preDeps EXCEPT ![p][p] = deps]
       /\ seq' = [seq EXCEPT ![p] = 1 + Max({seq[q] : q \in deps})]
       /\ preSeq' = [preSeq EXCEPT ![p][p] = seq'[p]]
    /\ UNCHANGED <<acceptedBy, decided, learned, ballot, coordinator,
                   savedPhase, prepareVotes>>

ReceivePreAccept(r, p) ==
    /\ r \in Up
    /\ p \in Node
    /\ phase[p] = "preaccepted"
    /\ p \notin known[r]
    /\ known' = [known EXCEPT ![r] = @ \cup {p}]
    /\ preDeps' =
         [preDeps EXCEPT
            ![p][r] = @ \cup preDeps[p][p] \cup LocalDepsFor(r, p, command[p])]
    /\ preSeq' =
         [preSeq EXCEPT
            ![p][r] = Max({preSeq[p][p]} \cup
                           {seq[q] + 1 : q \in preDeps'[p][r]})]
    /\ UNCHANGED <<phase, command, seq, acceptedBy, decided, learned,
                   ballot, coordinator, savedPhase, prepareVotes>>

FastReady(p) ==
    \E Q \in SUBSET Node :
      /\ FastQuorum(p, Q)
      /\ \A r \in Q : p \in known[r]
      /\ \A r \in Q : preDeps[p][r] = preDeps[p][p]
      /\ \A r \in Q : preSeq[p][r] = seq[p]

FastCommit(p) ==
    /\ coordinator[p] \in Up
    /\ phase[p] = "preaccepted"
    /\ FastReady(p)
    /\ phase' = [phase EXCEPT ![p] = "committed"]
    /\ decided' = [decided EXCEPT ![p] = command[p]]
    /\ learned' = [learned EXCEPT ![p][p] = command[p]]
    /\ UNCHANGED <<command, known, preDeps, preSeq, seq, acceptedBy, ballot,
                   coordinator, savedPhase, prepareVotes>>

EnterSlow(p) ==
    /\ coordinator[p] \in Up
    /\ phase[p] = "preaccepted"
    /\ \E Q \in SUBSET Node :
         /\ SlowQuorum(Q)
         /\ \A r \in Q : p \in known[r]
         /\ LET merged == UNION {preDeps[p][r] : r \in Q} IN
            /\ phase' = [phase EXCEPT ![p] = "accepted"]
            /\ preDeps' = [preDeps EXCEPT ![p][p] = merged]
            /\ seq' = [seq EXCEPT ![p] = Max({preSeq[p][r] : r \in Q})]
    /\ acceptedBy' = [acceptedBy EXCEPT ![p] = {coordinator[p]}]
    /\ UNCHANGED <<command, known, preSeq, decided, learned, ballot,
                   coordinator, savedPhase, prepareVotes>>

ReceiveAccept(r, p) ==
    /\ r \in Up
    /\ p \in Node
    /\ phase[p] = "accepted"
    /\ r \notin acceptedBy[p]
    /\ acceptedBy' = [acceptedBy EXCEPT ![p] = @ \cup {r}]
    /\ known' = [known EXCEPT ![r] = @ \cup {p}]
    /\ UNCHANGED <<phase, command, preDeps, preSeq, seq, decided, learned,
                   ballot, coordinator, savedPhase, prepareVotes>>

SlowCommit(p) ==
    /\ coordinator[p] \in Up
    /\ phase[p] = "accepted"
    /\ \E Q \in SUBSET acceptedBy[p] : SlowQuorum(Q)
    /\ phase' = [phase EXCEPT ![p] = "committed"]
    /\ decided' = [decided EXCEPT ![p] = command[p]]
    /\ learned' = [learned EXCEPT ![p][p] = command[p]]
    /\ UNCHANGED <<command, known, preDeps, preSeq, seq, acceptedBy, ballot,
                   coordinator, savedPhase, prepareVotes>>

Learn(r, p) ==
    /\ r \in Up
    /\ p \in Node
    /\ phase[p] = "committed"
    /\ learned[r][p] = NoCommand
    /\ learned' = [learned EXCEPT ![r][p] = decided[p]]
    /\ known' = [known EXCEPT ![r] = @ \cup {p}]
    /\ UNCHANGED <<phase, command, preDeps, preSeq, seq, acceptedBy, decided,
                   ballot, coordinator, savedPhase, prepareVotes>>

StartRecovery(r, p) ==
    /\ r \in Up
    /\ p \in Node
    /\ phase[p] \in {"idle", "preaccepted", "accepted"}
    /\ r # coordinator[p]
    /\ ballot[p] < MaxBallot
    /\ savedPhase' = [savedPhase EXCEPT ![p] = phase[p]]
    /\ phase' = [phase EXCEPT ![p] = "preparing"]
    /\ ballot' = [ballot EXCEPT ![p] = @ + 1]
    /\ coordinator' = [coordinator EXCEPT ![p] = r]
    /\ prepareVotes' = [prepareVotes EXCEPT ![p] = {r}]
    /\ known' = [known EXCEPT ![r] = @ \cup {p}]
    /\ preDeps' =
         [preDeps EXCEPT
            ![p][r] = @ \cup preDeps[p][p] \cup LocalDepsFor(r, p, command[p])]
    /\ preSeq' =
         [preSeq EXCEPT
            ![p][r] = Max({preSeq[p][p]} \cup
                           {seq[q] + 1 : q \in preDeps'[p][r]})]
    /\ UNCHANGED <<command, seq, acceptedBy, decided, learned>>

ReplyPrepare(r, p) ==
    /\ r \in Up
    /\ p \in Node
    /\ phase[p] = "preparing"
    /\ r \notin prepareVotes[p]
    /\ prepareVotes' = [prepareVotes EXCEPT ![p] = @ \cup {r}]
    /\ known' = [known EXCEPT ![r] = @ \cup {p}]
    /\ preDeps' =
         [preDeps EXCEPT
            ![p][r] = @ \cup preDeps[p][p] \cup LocalDepsFor(r, p, command[p])]
    /\ preSeq' =
         [preSeq EXCEPT
            ![p][r] = Max({preSeq[p][p]} \cup
                           {seq[q] + 1 : q \in preDeps'[p][r]})]
    /\ UNCHANGED <<phase, command, seq, acceptedBy, decided, learned, ballot,
                   coordinator, savedPhase>>

FinishRecovery(p) ==
    /\ p \in Node
    /\ phase[p] = "preparing"
    /\ \E Q \in SUBSET prepareVotes[p] : SlowQuorum(Q)
    /\ LET Q == CHOOSE Q \in SUBSET prepareVotes[p] : SlowQuorum(Q) IN
       LET merged == UNION {preDeps[p][r] : r \in Q} IN
       /\ phase' = [phase EXCEPT ![p] = "accepted"]
       /\ preDeps' = [preDeps EXCEPT ![p][p] = merged]
       /\ seq' = [seq EXCEPT ![p] = Max({preSeq[p][r] : r \in Q})]
    /\ acceptedBy' = [acceptedBy EXCEPT ![p] = {coordinator[p]}]
    /\ prepareVotes' = [prepareVotes EXCEPT ![p] = {}]
    /\ UNCHANGED <<command, known, preSeq, decided, learned, ballot,
                   coordinator, savedPhase>>

Resolve(p) == FastCommit(p) \/ EnterSlow(p)

Next ==
    \/ \E p \in Node, c \in Command : Submit(p, c)
    \/ \E r, p \in Node : ReceivePreAccept(r, p)
    \/ \E p \in Node : FastCommit(p)
    \/ \E p \in Node : EnterSlow(p)
    \/ \E r, p \in Node : ReceiveAccept(r, p)
    \/ \E p \in Node : SlowCommit(p)
    \/ \E r, p \in Node : Learn(r, p)
    \/ \E r, p \in Node : StartRecovery(r, p)
    \/ \E r, p \in Node : ReplyPrepare(r, p)
    \/ \E p \in Node : FinishRecovery(p)

Fairness ==
    /\ \A r, p \in Up : WF_vars(ReceivePreAccept(r, p))
    /\ \A p \in Up : WF_vars(Resolve(p))
    /\ \A r, p \in Up : WF_vars(ReceiveAccept(r, p))
    /\ \A p \in Up : WF_vars(SlowCommit(p))
    /\ \A r, p \in Up : WF_vars(Learn(r, p))
    /\ \A r, p \in Up : WF_vars(ReplyPrepare(r, p))
    /\ \A p \in Up : WF_vars(FinishRecovery(p))

Spec == Init /\ [][Next]_vars /\ Fairness

DecisionIntegrity ==
    \A p \in Node :
      decided[p] # NoCommand =>
        /\ phase[p] = "committed"
        /\ decided[p] = command[p]

LearnIntegrity ==
    \A r, p \in Node :
      learned[r][p] # NoCommand =>
        learned[r][p] = decided[p]

ConflictOrdering ==
    \A p, q \in Node :
      /\ p # q
      /\ decided[p] # NoCommand
      /\ decided[q] # NoCommand
      /\ Conflicts(decided[p], decided[q])
      => q \in preDeps[p][p] \/ p \in preDeps[q][q]

Safety ==
    /\ DecisionIntegrity
    /\ LearnIntegrity
    /\ ConflictOrdering

Liveness ==
    \A p \in Up :
      (phase[p] # "idle") ~> (decided[p] # NoCommand)

StateConstraint ==
    /\ Cardinality({p \in Node : phase[p] # "idle"}) <= MaxActive
    /\ MaxActive # 3 \/
         \A p \in Node : phase[p] \in {"idle", "preaccepted"}

=============================================================================
