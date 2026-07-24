#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[4]
PRIVATE = ROOT / "dataset/tasks/chang-roberts-election/evaluator"
BASE = ROOT / "examples/submissions/chang-roberts-election/direct"
OUT = ROOT / "dataset/tasks/chang-roberts-election/evaluator/mutants"

def s(a,*xs): return {"action":a,"arguments":list(xs),"post":{}}
S1,S2,S3 = s("Start","1"),s("Start","2"),s("Start","3")
H13,H22,H31 = s("Handle","1","3"),s("Handle","2","2"),s("Handle","3","1")
H12,H23,H32 = s("Handle","1","2"),s("Handle","2","3"),s("Handle","3","2")
H11,H21,H33 = s("Handle","1","1"),s("Handle","2","1"),s("Handle","3","3")
E=[S2,S3,H31,S1,H11,H21]
def w(i,k,d,steps): return {"witness_id":i,"kind":k,"description":d,"steps":steps,"config":"small","machine_validated":False,"audit_result_digest":None}

pos=[
w("positive-start-1","positive","Node 1 performs startup.",[S1]),
w("positive-start-2","positive","Node 2 performs startup.",[S2]),
w("positive-start-3","positive","Node 3 performs startup.",[S3]),
w("positive-start-all","positive","All nodes may initiate concurrently.",[S1,S2,S3]),
w("positive-handle-id3-at-2","positive","Node 2 handles node 1's identifier.",[S1,S2,H23]),
w("positive-handle-id2-at-1","positive","Node 1 handles node 3's identifier.",[S3,S1,H12]),
w("positive-forward-min-at-3","positive","Node 3 handles and forwards the minimum identifier.",[S2,S3,H31]),
w("positive-forward-min-at-1","positive","The minimum identifier advances a second hop.",[S2,S3,H31,S1,H11]),
w("positive-elect-min","positive","The minimum initiator receives its own identifier.",E),
w("positive-extinguish-id3","positive","A smaller candidate discards identifier 3 before another node starts.",[S1,S2,H23,S3]),
w("positive-lost-forwards-id3","positive","A non-initiator forwards identifier 3.",[S1,S2,H23,S3,H33]),
w("positive-all-messages-first","positive","All startup messages may coexist.",[S3,S1,S2]),
w("positive-handle-order-a","positive","Incoming messages are handled asynchronously.",[S1,S2,S3,H12,H23]),
w("positive-handle-order-b","positive","A different asynchronous order is legal.",[S1,S2,S3,H31,H12]),
w("positive-min-before-others","positive","The minimum message may move before other messages.",[S3,S2,H31,S1,H11]),
w("positive-other-before-min","positive","A larger message may be handled before the minimum.",[S1,S2,H23,S3,H31]),
w("positive-forward-after-loss","positive","A newly lost candidate forwards later traffic.",[S3,S1,H12,S2,H23]),
w("positive-election-with-extra","positive","Election tolerates another message in flight.",[S1,S2,S3,H31,H12,H11,H21]),
w("positive-start-reordered-election","positive","Startup scheduling does not change the winner.",[S3,S1,S2,H31,H11,H21]),
w("positive-single-initiator-election","positive","One initiator's message completes the ring.",[S2,S1,S3,H31,H11,H21]),
]
neg=[
w("negative-handle-initial","negative","No message exists initially.",[s("Handle","1","1")]),
w("negative-handle-before-start-1","negative","Node 1 has not entered receive control.",[S2,S3,H31,s("Handle","1","1")]),
w("negative-handle-before-start-2","negative","Node 2 has not entered receive control.",[S1,s("Handle","2","3")]),
w("negative-handle-before-start-3","negative","Node 3 has not entered receive control.",[S2,s("Handle","3","1")]),
w("negative-start-twice-1","negative","Startup executes once.",[S1,S1]),
w("negative-start-twice-2","negative","Startup executes once at node 2.",[S2,S2]),
w("negative-start-twice-3","negative","Startup executes once at node 3.",[S3,S3]),
w("negative-wrong-successor-id3","negative","Identifier 3 is sent to node 2, not node 1.",[S1,s("Handle","1","3")]),
w("negative-wrong-successor-id1","negative","Identifier 1 is sent to node 3, not node 2.",[S2,s("Handle","2","1")]),
w("negative-wrong-successor-id2","negative","Identifier 2 is sent to node 1, not node 3.",[S3,s("Handle","3","2")]),
w("negative-consume-id3-twice","negative","Handling removes identifier 3.",[S1,S2,H23,H23]),
w("negative-consume-id2-twice","negative","Handling removes identifier 2.",[S3,S1,H12,H12]),
w("negative-consume-id1-twice","negative","Handling removes identifier 1.",[S2,S3,H31,H31]),
w("negative-unknown-id","negative","Only configured identifiers are messages.",[S1,S2,s("Handle","2","99")]),
    w("negative-post-election-repeat","negative","The elected identifier has already been consumed.",E+[H31]),
    w("negative-own-id2-repeat","negative","Node 2 cannot consume its returned identifier twice.",[S3,S1,H12,S2,H22,H22]),
w("negative-node-zero-handle","negative","Handle node must be in the ring.",[s("Handle","0","1")]),
w("negative-node-four-handle","negative","Handle node must be in the ring.",[s("Handle","4","1")]),
w("negative-own-id-too-early","negative","A returned identifier cannot be handled twice at the preceding node.",[S2,S3,H31,S1,H11,H11]),
w("negative-min-skips-hop","negative","The minimum identifier cannot skip node 1.",[S2,S3,H31,S1,s("Handle","2","1")]),
]
tr={"schema_version":"1.0","task_id":"chang-roberts-election","witnesses":pos+neg}
PRIVATE.joinpath("traces.yaml").write_text(yaml.safe_dump(tr,sort_keys=False))

def once(x,a,b):
 if x.count(a)!=1: raise RuntimeError((a,x.count(a)))
 return x.replace(a,b,1)
src=BASE.joinpath("Solution.tla").read_text()
ts=[
("send-to-self","reordered_message","Startup sends to self, not successor.","negative-wrong-successor-id3",lambda x:once(x,"![Succ(n)] = @ \\cup {Id[n]}","![n] = @ \\cup {Id[n]}")),
("send-successor-id","reordered_message","Startup sends the successor's identifier.","negative-wrong-successor-id3",lambda x:once(x,"{Id[n]}]\n               ELSE msgs","{Id[Succ(n)]}]\n               ELSE msgs")),
("start-disabled","dropped_guard","Disable startup.","positive-start-1",lambda x:once(x,"Start(n) ==\n  /\\ n \\in Node","Start(n) ==\n  /\\ FALSE\n  /\\ n \\in Node")),
("handle-unsent","dropped_guard","Handle an identifier absent from the incoming set.","negative-handle-initial",lambda x:once(x,"/\\ id \\in msgs[n]","/\\ id \\in IdSet")),
("lost-drops","missing_acknowledgement","Lost nodes discard instead of forward.","positive-lost-forwards-id3",lambda x:once(x,"THEN /\\ msgs' = [removed EXCEPT ![Succ(n)] = @ \\cup {id}]\n               /\\ UNCHANGED state","THEN /\\ msgs' = removed\n               /\\ UNCHANGED state")),
("lost-sends-self","reordered_message","Lost nodes forward to themselves.","positive-lost-forwards-id3",lambda x:once(x,"THEN /\\ msgs' = [removed EXCEPT ![Succ(n)] = @ \\cup {id}]\n               /\\ UNCHANGED state","THEN /\\ msgs' = [removed EXCEPT ![n] = @ \\cup {id}]\n               /\\ UNCHANGED state")),
("reverse-comparison","stale_epoch","Use greater-than and elect the maximum artifact-dual.","positive-elect-min",lambda x:once(x,"ELSE IF id < Id[n]","ELSE IF id > Id[n]")),
("lower-does-not-forward","missing_acknowledgement","A defeated candidate drops the lower identifier.","positive-forward-min-at-3",lambda x:once(x,"/\\ msgs' = [removed EXCEPT ![Succ(n)] = @ \\cup {id}]\n            ELSE","/\\ msgs' = removed\n            ELSE")),
("lower-does-not-lose","dropped_guard","A candidate forwards a lower ID without losing.","positive-forward-after-loss",lambda x:once(x,"/\\ state' = [state EXCEPT ![n] = \"lost\"]","/\\ state' = state")),
("higher-forwarded","duplicate_message","Forward rather than extinguish a higher identifier.","negative-consume-id3-twice",lambda x:once(x,"ELSE /\\ msgs' = removed\n                 /\\ state'","ELSE /\\ msgs' = [removed EXCEPT ![Succ(n)] = @ \\cup {id}]\n                 /\\ state'")),
("own-id-no-win","dropped_guard","Receiving one's own ID does not declare victory.","positive-elect-min",lambda x:once(x,"THEN [state EXCEPT ![n] = \"won\"]\n                               ELSE state","THEN state\n                               ELSE state")),
("handle-disabled","dropped_guard","Disable all receive handling.","positive-forward-min-at-3",lambda x:once(x,"Handle(n, id) ==\n  /\\ n \\in Node","Handle(n, id) ==\n  /\\ FALSE\n  /\\ n \\in Node")),
("no-initiators","dropped_guard","Force every node to be a non-initiator.","positive-elect-min",lambda x:once(x,"/\\ initiator \\in [Node -> BOOLEAN]\n  /\\ state =","/\\ initiator = [n \\in Node |-> FALSE]\n  /\\ state =")),
("omit-fairness","weakened_fairness","Remove per-node weak fairness.","positive-elect-min",lambda x:once(x,"Spec == /\\ Init /\\ [][Next]_vars\n        /\\ \\A n \\in Node : WF_vars(NodeStep(n))","Spec == Init /\\ [][Next]_vars")),
]
cfg=BASE.joinpath("Solution.cfg").read_text(); man=BASE.joinpath("submission.json").read_text()
records=[]
for mid,kind,desc,wid,fn in ts:
 d=OUT/mid; d.mkdir(parents=True,exist_ok=True); mut=fn(src)
 d.joinpath("Solution.tla").write_text(mut); d.joinpath("Solution.cfg").write_text(cfg); d.joinpath("submission.json").write_text(man)
 records.append({"mutant_id":mid,"kind":kind,"description":desc,"changed_assumption":desc,"distinguishing_witness":wid,"machine_distinguished":False,"audit_result_digest":None,"failed_gates":[]})
PRIVATE.joinpath("mutants.yaml").write_text(yaml.safe_dump({"schema_version":"1.0","task_id":"chang-roberts-election","mutants":records},sort_keys=False))
OUT.mkdir(parents=True,exist_ok=True)
OUT.joinpath("generation.json").write_text(json.dumps({"positive":20,"negative":20,"mutants":14},indent=2)+"\n")
for name,repl in {"counterfactual-liveness-false":"Liveness == FALSE","counterfactual-liveness-unconditional":"Liveness == <>(\\E n \\in Node : state[n] = \"won\")"}.items():
 d=OUT/name; d.mkdir(parents=True,exist_ok=True); m=once(src,src[src.index("Liveness =="):src.index("StateConstraint")].rstrip(),repl)
 d.joinpath("Solution.tla").write_text(m); d.joinpath("Solution.cfg").write_text(cfg); d.joinpath("submission.json").write_text(man)
