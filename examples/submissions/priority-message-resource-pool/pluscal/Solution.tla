------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Client, Resource

Message ==
    [kind : {"request", "allocate", "return"},
     client : Client,
     resources : SUBSET Resource]

Requesters ==
    {<<"request", c, rs>> :
       c \in Client, rs \in SUBSET Resource \ {{}}}
RequestReceivers == {<<"receive-request", m>> : m \in Message}
AllocationCandidates ==
    {<<"allocate", c, rs>> :
       c \in Client, rs \in SUBSET Resource \ {{}}}
AllocationFairness == {<<"allocate-fair", c>> : c \in Client}
AllocationReceivers == {<<"receive-allocation", m>> : m \in Message}
ReturnCandidates ==
    {<<"return", c, rs>> :
       c \in Client, rs \in SUBSET Resource \ {{}}}
ReturnFairness == {<<"return-fair", c>> : c \in Client}
ReturnReceivers == {<<"receive-return", m>> : m \in Message}

(*
--algorithm PriorityMessageResourcePool {
variables
  pending = [c \in Client |-> {}],
  granted = [c \in Client |-> {}],
  order = <<>>,
  wanted = [c \in Client |-> {}],
  owned = [c \in Client |-> {}],
  mail = {};

define {
  Range(f) == {f[x] : x \in DOMAIN f}
  Available == Resource \ UNION {granted[c] : c \in Client}
  ToSchedule ==
      {c \in Client : pending[c] # {} /\ c \notin Range(order)}

  PermSeqs(S) ==
      LET perms[ss \in SUBSET S] ==
          IF ss = {}
          THEN {<<>>}
          ELSE
            LET ps == [x \in ss |->
                         {Append(sq, x) : sq \in perms[ss \ {x}]}]
            IN UNION {ps[x] : x \in ss}
      IN perms[S]

  Drop(seq, i) ==
      SubSeq(seq, 1, i - 1) \o SubSeq(seq, i + 1, Len(seq))

  EligibleAt(c, rs, i) ==
      /\ c \in Client
      /\ rs \in SUBSET Resource \ {{}}
      /\ rs \subseteq Available \cap pending[c]
      /\ i \in DOMAIN order
      /\ order[i] = c
      /\ \A j \in 1..(i - 1) : pending[order[j]] \cap rs = {}

  EligibleSets(c) ==
      {rs \in SUBSET Resource \ {{}} :
         \E i \in DOMAIN order : EligibleAt(c, rs, i)}
}

process (Requester \in Requesters) {
RequestStep:
  while (TRUE) {
    await wanted[self[2]] = {} /\ owned[self[2]] = {};
    wanted[self[2]] := self[3];
    mail := mail \cup
      {[kind |-> "request", client |-> self[2], resources |-> self[3]]};
  };
}

fair process (RequestReceiver \in RequestReceivers) {
ReceiveRequestStep:
  while (TRUE) {
    await self[2] \in mail
          /\ self[2].kind = "request"
          /\ granted[self[2].client] = {};
    pending[self[2].client] := self[2].resources;
    mail := mail \ {self[2]};
  };
}

fair process (Scheduler = "schedule") {
ScheduleStep:
  while (TRUE) {
    await ToSchedule # {};
    with (sq \in PermSeqs(ToSchedule)) {
      order := order \o sq;
    };
  };
}

process (AllocationCandidate \in AllocationCandidates) {
AllocateStep:
  while (TRUE) {
    with (i \in {k \in DOMAIN order :
                   EligibleAt(self[2], self[3], k)}) {
      granted[self[2]] := granted[self[2]] \cup self[3];
      order := IF self[3] = pending[self[2]]
               THEN Drop(order, i)
               ELSE order;
      pending[self[2]] := pending[self[2]] \ self[3];
      mail := mail \cup
        {[kind |-> "allocate",
          client |-> self[2],
          resources |-> self[3]]};
    };
  };
}

fair process (FairAllocator \in AllocationFairness) {
FairAllocateStep:
  while (TRUE) {
    with (rs \in EligibleSets(self[2])) {
      with (i \in {k \in DOMAIN order :
                     EligibleAt(self[2], rs, k)}) {
        granted[self[2]] := granted[self[2]] \cup rs;
        order := IF rs = pending[self[2]]
                 THEN Drop(order, i)
                 ELSE order;
        pending[self[2]] := pending[self[2]] \ rs;
        mail := mail \cup
          {[kind |-> "allocate",
            client |-> self[2],
            resources |-> rs]};
      };
    };
  };
}

fair process (AllocationReceiver \in AllocationReceivers) {
ReceiveAllocationStep:
  while (TRUE) {
    await self[2] \in mail /\ self[2].kind = "allocate";
    owned[self[2].client] :=
        owned[self[2].client] \cup self[2].resources;
    wanted[self[2].client] :=
        wanted[self[2].client] \ self[2].resources;
    mail := mail \ {self[2]};
  };
}

process (ReturnCandidate \in ReturnCandidates) {
ReturnStep:
  while (TRUE) {
    await self[3] \subseteq owned[self[2]];
    owned[self[2]] := owned[self[2]] \ self[3];
    mail := mail \cup
      {[kind |-> "return", client |-> self[2], resources |-> self[3]]};
  };
}

fair process (FairReturner \in ReturnFairness) {
FairReturnStep:
  while (TRUE) {
    await wanted[self[2]] = {} /\ owned[self[2]] # {};
    mail := mail \cup
      {[kind |-> "return",
        client |-> self[2],
        resources |-> owned[self[2]]]};
    owned[self[2]] := {};
  };
}

fair process (ReturnReceiver \in ReturnReceivers) {
ReceiveReturnStep:
  while (TRUE) {
    await self[2] \in mail /\ self[2].kind = "return";
    granted[self[2].client] :=
        granted[self[2].client] \ self[2].resources;
    mail := mail \ {self[2]};
  };
}
}
*)
\* BEGIN TRANSLATION (chksum(pcal) = "83f814c1" /\ chksum(tla) = "cae1c8fc")
VARIABLES pending, granted, order, wanted, owned, mail

(* define statement *)
Range(f) == {f[x] : x \in DOMAIN f}
Available == Resource \ UNION {granted[c] : c \in Client}
ToSchedule ==
    {c \in Client : pending[c] # {} /\ c \notin Range(order)}

PermSeqs(S) ==
    LET perms[ss \in SUBSET S] ==
        IF ss = {}
        THEN {<<>>}
        ELSE
          LET ps == [x \in ss |->
                       {Append(sq, x) : sq \in perms[ss \ {x}]}]
          IN UNION {ps[x] : x \in ss}
    IN perms[S]

Drop(seq, i) ==
    SubSeq(seq, 1, i - 1) \o SubSeq(seq, i + 1, Len(seq))

EligibleAt(c, rs, i) ==
    /\ c \in Client
    /\ rs \in SUBSET Resource \ {{}}
    /\ rs \subseteq Available \cap pending[c]
    /\ i \in DOMAIN order
    /\ order[i] = c
    /\ \A j \in 1..(i - 1) : pending[order[j]] \cap rs = {}

EligibleSets(c) ==
    {rs \in SUBSET Resource \ {{}} :
       \E i \in DOMAIN order : EligibleAt(c, rs, i)}


vars == << pending, granted, order, wanted, owned, mail >>

ProcSet == (Requesters) \cup (RequestReceivers) \cup {"schedule"} \cup (AllocationCandidates) \cup (AllocationFairness) \cup (AllocationReceivers) \cup (ReturnCandidates) \cup (ReturnFairness) \cup (ReturnReceivers)

Init == (* Global variables *)
        /\ pending = [c \in Client |-> {}]
        /\ granted = [c \in Client |-> {}]
        /\ order = <<>>
        /\ wanted = [c \in Client |-> {}]
        /\ owned = [c \in Client |-> {}]
        /\ mail = {}

Requester(self) == /\ wanted[self[2]] = {} /\ owned[self[2]] = {}
                   /\ wanted' = [wanted EXCEPT ![self[2]] = self[3]]
                   /\ mail' = (      mail \cup
                               {[kind |-> "request", client |-> self[2], resources |-> self[3]]})
                   /\ UNCHANGED << pending, granted, order, owned >>

RequestReceiver(self) == /\ self[2] \in mail
                            /\ self[2].kind = "request"
                            /\ granted[self[2].client] = {}
                         /\ pending' = [pending EXCEPT ![self[2].client] = self[2].resources]
                         /\ mail' = mail \ {self[2]}
                         /\ UNCHANGED << granted, order, wanted, owned >>

Scheduler == /\ ToSchedule # {}
             /\ \E sq \in PermSeqs(ToSchedule):
                  order' = order \o sq
             /\ UNCHANGED << pending, granted, wanted, owned, mail >>

AllocationCandidate(self) == /\ \E i \in {k \in DOMAIN order :
                                            EligibleAt(self[2], self[3], k)}:
                                  /\ granted' = [granted EXCEPT ![self[2]] = granted[self[2]] \cup self[3]]
                                  /\ order' = (IF self[3] = pending[self[2]]
                                               THEN Drop(order, i)
                                               ELSE order)
                                  /\ pending' = [pending EXCEPT ![self[2]] = pending[self[2]] \ self[3]]
                                  /\ mail' = (      mail \cup
                                              {[kind |-> "allocate",
                                                client |-> self[2],
                                                resources |-> self[3]]})
                             /\ UNCHANGED << wanted, owned >>

FairAllocator(self) == /\ \E rs \in EligibleSets(self[2]):
                            \E i \in {k \in DOMAIN order :
                                        EligibleAt(self[2], rs, k)}:
                              /\ granted' = [granted EXCEPT ![self[2]] = granted[self[2]] \cup rs]
                              /\ order' = (IF rs = pending[self[2]]
                                           THEN Drop(order, i)
                                           ELSE order)
                              /\ pending' = [pending EXCEPT ![self[2]] = pending[self[2]] \ rs]
                              /\ mail' = (      mail \cup
                                          {[kind |-> "allocate",
                                            client |-> self[2],
                                            resources |-> rs]})
                       /\ UNCHANGED << wanted, owned >>

AllocationReceiver(self) == /\ self[2] \in mail /\ self[2].kind = "allocate"
                            /\ owned' = [owned EXCEPT ![self[2].client] = owned[self[2].client] \cup self[2].resources]
                            /\ wanted' = [wanted EXCEPT ![self[2].client] = wanted[self[2].client] \ self[2].resources]
                            /\ mail' = mail \ {self[2]}
                            /\ UNCHANGED << pending, granted, order >>

ReturnCandidate(self) == /\ self[3] \subseteq owned[self[2]]
                         /\ owned' = [owned EXCEPT ![self[2]] = owned[self[2]] \ self[3]]
                         /\ mail' = (      mail \cup
                                     {[kind |-> "return", client |-> self[2], resources |-> self[3]]})
                         /\ UNCHANGED << pending, granted, order, wanted >>

FairReturner(self) == /\ wanted[self[2]] = {} /\ owned[self[2]] # {}
                      /\ mail' = (      mail \cup
                                  {[kind |-> "return",
                                    client |-> self[2],
                                    resources |-> owned[self[2]]]})
                      /\ owned' = [owned EXCEPT ![self[2]] = {}]
                      /\ UNCHANGED << pending, granted, order, wanted >>

ReturnReceiver(self) == /\ self[2] \in mail /\ self[2].kind = "return"
                        /\ granted' = [granted EXCEPT ![self[2].client] = granted[self[2].client] \ self[2].resources]
                        /\ mail' = mail \ {self[2]}
                        /\ UNCHANGED << pending, order, wanted, owned >>

Next == Scheduler
           \/ (\E self \in Requesters: Requester(self))
           \/ (\E self \in RequestReceivers: RequestReceiver(self))
           \/ (\E self \in AllocationCandidates: AllocationCandidate(self))
           \/ (\E self \in AllocationFairness: FairAllocator(self))
           \/ (\E self \in AllocationReceivers: AllocationReceiver(self))
           \/ (\E self \in ReturnCandidates: ReturnCandidate(self))
           \/ (\E self \in ReturnFairness: FairReturner(self))
           \/ (\E self \in ReturnReceivers: ReturnReceiver(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in RequestReceivers : WF_vars(RequestReceiver(self))
        /\ WF_vars(Scheduler)
        /\ \A self \in AllocationFairness : WF_vars(FairAllocator(self))
        /\ \A self \in AllocationReceivers : WF_vars(AllocationReceiver(self))
        /\ \A self \in ReturnFairness : WF_vars(FairReturner(self))
        /\ \A self \in ReturnReceivers : WF_vars(ReturnReceiver(self))

\* END TRANSLATION 

\* The pinned PlusCal translator inserts generated TLA+ at this location.
\* This handwritten source is intentionally unverified until that serialized
\* toolchain step has run.

\* Exact public-action wrappers. After translation, each delegates to a
\* tagged one-label process whose projected step has the required semantics.
Request(client, resources) ==
    /\ client \in Client
    /\ resources \in SUBSET Resource \ {{}}
    /\ Requester(<<"request", client, resources>>)

RReq(message) ==
    /\ message \in Message
    /\ RequestReceiver(<<"receive-request", message>>)

Schedule == Scheduler

Allocate(client, resources) ==
    /\ client \in Client
    /\ resources \in SUBSET Resource \ {{}}
    /\ AllocationCandidate(<<"allocate", client, resources>>)

RAlloc(message) ==
    /\ message \in Message
    /\ AllocationReceiver(<<"receive-allocation", message>>)

Return(client, resources) ==
    /\ client \in Client
    /\ resources \in SUBSET Resource \ {{}}
    /\ ReturnCandidate(<<"return", client, resources>>)

RRet(message) ==
    /\ message \in Message
    /\ ReturnReceiver(<<"receive-return", message>>)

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
