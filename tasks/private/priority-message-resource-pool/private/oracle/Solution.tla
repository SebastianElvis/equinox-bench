------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Client, Resource

Message ==
    [kind : {"request", "allocate", "return"},
     client : Client,
     resources : SUBSET Resource]

VARIABLES pending, granted, order, wanted, owned, mail
vars == <<pending, granted, order, wanted, owned, mail>>

Range(f) == {f[x] : x \in DOMAIN f}
Available == Resource \ UNION {granted[c] : c \in Client}
ToSchedule == {c \in Client : pending[c] # {} /\ c \notin Range(order)}

PermSeqs(S) ==
    LET perms[ss \in SUBSET S] ==
        IF ss = {} THEN {<<>>}
        ELSE LET ps == [x \in ss |->
                          {Append(sq, x) : sq \in perms[ss \ {x}]}]
             IN UNION {ps[x] : x \in ss}
    IN perms[S]

Drop(seq, i) == SubSeq(seq, 1, i - 1) \o SubSeq(seq, i + 1, Len(seq))

Init ==
    /\ pending = [c \in Client |-> {}]
    /\ granted = [c \in Client |-> {}]
    /\ order = <<>>
    /\ wanted = [c \in Client |-> {}]
    /\ owned = [c \in Client |-> {}]
    /\ mail = {}

Request(client, resources) ==
    /\ client \in Client
    /\ resources \in SUBSET Resource \ {{}}
    /\ wanted[client] = {}
    /\ owned[client] = {}
    /\ wanted' = [wanted EXCEPT ![client] = resources]
    /\ mail' = mail \cup
         {[kind |-> "request", client |-> client, resources |-> resources]}
    /\ UNCHANGED <<pending, granted, order, owned>>

RReq(message) ==
    /\ message \in mail
    /\ message.kind = "request"
    /\ granted[message.client] = {}
    /\ pending' = [pending EXCEPT ![message.client] = message.resources]
    /\ mail' = mail \ {message}
    /\ UNCHANGED <<granted, order, wanted, owned>>

Schedule ==
    /\ ToSchedule # {}
    /\ \E sq \in PermSeqs(ToSchedule) : order' = order \o sq
    /\ UNCHANGED <<pending, granted, wanted, owned, mail>>

Allocate(client, resources) ==
    /\ client \in Client
    /\ resources \in SUBSET Resource \ {{}}
    /\ resources \subseteq Available \cap pending[client]
    /\ \E i \in DOMAIN order :
         /\ order[i] = client
         /\ \A j \in 1..(i - 1) : pending[order[j]] \cap resources = {}
         /\ order' = IF resources = pending[client]
                       THEN Drop(order, i)
                       ELSE order
    /\ granted' = [granted EXCEPT ![client] = @ \cup resources]
    /\ pending' = [pending EXCEPT ![client] = @ \ resources]
    /\ mail' = mail \cup
         {[kind |-> "allocate", client |-> client, resources |-> resources]}
    /\ UNCHANGED <<wanted, owned>>

RAlloc(message) ==
    /\ message \in mail
    /\ message.kind = "allocate"
    /\ owned' = [owned EXCEPT ![message.client] = @ \cup message.resources]
    /\ wanted' = [wanted EXCEPT ![message.client] = @ \ message.resources]
    /\ mail' = mail \ {message}
    /\ UNCHANGED <<pending, granted, order>>

Return(client, resources) ==
    /\ client \in Client
    /\ resources \in SUBSET owned[client] \ {{}}
    /\ owned' = [owned EXCEPT ![client] = @ \ resources]
    /\ mail' = mail \cup
         {[kind |-> "return", client |-> client, resources |-> resources]}
    /\ UNCHANGED <<pending, granted, order, wanted>>

RRet(message) ==
    /\ message \in mail
    /\ message.kind = "return"
    /\ granted' =
         [granted EXCEPT ![message.client] = @ \ message.resources]
    /\ mail' = mail \ {message}
    /\ UNCHANGED <<pending, order, wanted, owned>>

Next ==
    \/ \E c \in Client, rs \in SUBSET Resource : Request(c, rs)
    \/ \E m \in mail : RReq(m)
    \/ Schedule
    \/ \E c \in Client, rs \in SUBSET Resource : Allocate(c, rs)
    \/ \E m \in mail : RAlloc(m)
    \/ \E c \in Client, rs \in SUBSET Resource : Return(c, rs)
    \/ \E m \in mail : RRet(m)

Fairness ==
    /\ \A c \in Client : WF_vars(wanted[c] = {} /\ Return(c, owned[c]))
    /\ \A c \in Client :
         WF_vars(\E rs \in SUBSET Resource : Allocate(c, rs))
    /\ WF_vars(Schedule)
    /\ \A m \in Message :
         /\ WF_vars(RReq(m))
         /\ WF_vars(RAlloc(m))
         /\ WF_vars(RRet(m))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
    /\ Client # {}
    /\ Resource # {}
    /\ pending \in [Client -> SUBSET Resource]
    /\ granted \in [Client -> SUBSET Resource]
    /\ order \in Seq(Client)
    /\ wanted \in [Client -> SUBSET Resource]
    /\ owned \in [Client -> SUBSET Resource]
    /\ mail \in SUBSET Message

RequestMessages(c) ==
    {m.resources : m \in {x \in mail :
       x.kind = "request" /\ x.client = c}}
AllocateMessages(c) ==
    {m.resources : m \in {x \in mail :
       x.kind = "allocate" /\ x.client = c}}
ReturnMessages(c) ==
    {m.resources : m \in {x \in mail :
       x.kind = "return" /\ x.client = c}}

ResourceMutex ==
    /\ \A c1, c2 \in Client :
         c1 # c2 => granted[c1] \cap granted[c2] = {}
    /\ \A c1, c2 \in Client :
         c1 # c2 => owned[c1] \cap owned[c2] = {}

ScheduleInvariant ==
    /\ Len(order) = Cardinality(Range(order))
    /\ \A i \in DOMAIN order : pending[order[i]] # {}
    /\ \A i \in DOMAIN order :
         \A j \in 1..(i - 1) :
           granted[order[i]] \cap pending[order[j]] = {}

Conservation ==
    \A c \in Client :
      /\ Cardinality(RequestMessages(c)) <= 1
      /\ wanted[c] =
           pending[c] \cup UNION RequestMessages(c) \cup
           UNION AllocateMessages(c)
      /\ granted[c] =
           owned[c] \cup UNION AllocateMessages(c) \cup
           UNION ReturnMessages(c)

Safety == TypeOK /\ ResourceMutex /\ ScheduleInvariant /\ Conservation

ClientsWillReturn ==
    \A c \in Client : (wanted[c] = {}) ~> (owned[c] = {})
ClientsWillObtain ==
    \A c \in Client, r \in Resource :
      (r \in wanted[c]) ~> (r \in owned[c])
InfOftenSatisfied == \A c \in Client : []<>(wanted[c] = {})
Liveness == ClientsWillReturn /\ ClientsWillObtain /\ InfOftenSatisfied
StateConstraint == TRUE

=============================================================================
