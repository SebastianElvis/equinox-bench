----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets, Naturals, Sequences

CONSTANT Actor
ASSUME Actor # {}

Mode == {"read", "write"}
Request == Mode \X Actor
Requesters == Request
Finishers == Actor

(* --algorithm FIFOReadersWriters {
variables readers = {},
          writers = {},
          waiting = <<>>;

define {
  Queued(mode) ==
      {waiting[i][2] :
         i \in {j \in DOMAIN waiting : waiting[j][1] = mode}}
}

fair process (Requester \in Requesters) {
RequestLoop:
  while (TRUE) {
    await self[2] \notin Queued(self[1]);
    waiting := Append(waiting, self);
  };
}

fair process (Admitter = "admitter") {
AdmitLoop:
  while (TRUE) {
    await waiting # <<>> /\ writers = {};
    with (request = Head(waiting),
          mode = Head(waiting)[1],
          actor = Head(waiting)[2]) {
      await mode \in Mode;
      if (mode = "read") {
        readers := readers \cup {actor};
      } else {
        await readers = {};
        writers := writers \cup {actor};
      };
      waiting := Tail(waiting);
    };
  };
}

fair process (Finisher \in Finishers) {
FinishLoop:
  while (TRUE) {
    await self \in readers \cup writers;
    if (self \in readers) {
      readers := readers \ {self};
    } else {
      writers := writers \ {self};
    };
  };
}
} *)

\* BEGIN TRANSLATION
VARIABLES readers, writers, waiting

(* define statement *)
Queued(mode) ==
    {waiting[i][2] :
       i \in {j \in DOMAIN waiting : waiting[j][1] = mode}}


vars == << readers, writers, waiting >>

ProcSet == (Requesters) \cup {"admitter"} \cup (Finishers)

Init == (* Global variables *)
        /\ readers = {}
        /\ writers = {}
        /\ waiting = <<>>

Requester(self) == /\ self[2] \notin Queued(self[1])
                   /\ waiting' = Append(waiting, self)
                   /\ UNCHANGED << readers, writers >>

Admitter == /\ waiting # <<>> /\ writers = {}
            /\ LET request == Head(waiting) IN
                 LET mode == Head(waiting)[1] IN
                   LET actor == Head(waiting)[2] IN
                     /\ mode \in Mode
                     /\ IF mode = "read"
                           THEN /\ readers' = (readers \cup {actor})
                                /\ UNCHANGED writers
                           ELSE /\ readers = {}
                                /\ writers' = (writers \cup {actor})
                                /\ UNCHANGED readers
                     /\ waiting' = Tail(waiting)

Finisher(self) == /\ self \in readers \cup writers
                  /\ IF self \in readers
                        THEN /\ readers' = readers \ {self}
                             /\ UNCHANGED writers
                        ELSE /\ writers' = writers \ {self}
                             /\ UNCHANGED readers
                  /\ UNCHANGED waiting

Next == Admitter
           \/ (\E self \in Requesters: Requester(self))
           \/ (\E self \in Finishers: Finisher(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Requesters : WF_vars(Requester(self))
        /\ WF_vars(Admitter)
        /\ \A self \in Finishers : WF_vars(Finisher(self))

\* END TRANSLATION

RequestRead(a) == a \in Actor /\ Requester(<<"read", a>>)
RequestWrite(a) == a \in Actor /\ Requester(<<"write", a>>)
Admit == Admitter
Finish(a) == Finisher(a)

TypeOK ==
    /\ readers \subseteq Actor /\ writers \subseteq Actor
    /\ waiting \in Seq(Request)

Safety ==
    /\ TypeOK
    /\ ~(readers # {} /\ writers # {})
    /\ Cardinality(writers) <= 1

Liveness ==
    /\ \A a \in Actor : []<>(a \in readers) /\ []<>(a \notin readers)
    /\ \A a \in Actor : []<>(a \in writers) /\ []<>(a \notin writers)

=============================================================================
