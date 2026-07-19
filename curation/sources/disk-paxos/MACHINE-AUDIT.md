# Disk Paxos machine audit

Status: `machine_audited_pending_blind_reconstruction`.

## Frozen package

- Prompt version: `1.1`.
- Mutant-evaluation task digest:
  `sha256:764bce272d82445ed327e5e94fbe82b9c183f0f49c8d836a890eb972c2bca79d`.
- Final task digest:
  `sha256:33ba64ca8642d715beb3797b48b55d017e7b87b6e8ba6b8d293101f7d6a8ad22`.
- The refreshed local evidence used one scorer and one TLC worker. Pinned
  network-disabled Docker verification is delegated to release signoff.

The direct TLA+ golden and genuine translated PlusCal golden pass all ten
mandatory gates at the exact final task digest: package/build, execution,
non-vacuity, positive inclusion, negative exclusion, under-specification,
over-specification, safety, liveness/fairness, and robustness.

## Observable contract

The public manifest and prompt expose the exact representations consumed by
the private checker:

- `Phase == {"recovery", "phase1", "phase2", "done", "crashed"}`;
- `MaybeValue == Value \cup {None}`;
- `phase` has type `[Proc -> Phase]`;
- `localAcceptedValue` and `decision` have type `[Proc -> MaybeValue]`; and
- `acceptedValue` has type `[Disk -> [Proc -> MaybeValue]]`.

The phase values are quoted strings with exactly the spelling above. `None`
is the distinguished supplied model value, not the string `"None"`.
`tlabench lint-contract` checks all 17 observable variables and both aliases
with no issue. The private evaluator API audit also passes.

## Trace and mutant evidence

The fresh trace basis contains 23 positive and 24 negative witnesses. All
47 replay successfully, with no failed witness. Its SHA-256 evidence is:

- `private/traces.yaml`:
  `60718c08c909b6546846363616b37e70db36df8160e04d4415e155435d059210`;
- trace audit:
  `473d0e5a57ad8f635a0c8cf9c5330a2400da88fad5aac9102cd9cf2d1b2a3e29`.

All 14 retained semantic mutants are killed (kill rate 1.0). Nine have exact
negative-trace witnesses and were freshly distinguished by targeted
mutant-as-oracle TLC replay: recovery without a quorum, wrong ballot owner,
non-increasing ballot start, write during recovery, read before write,
partial-disk phase one, phase two without a quorum, failure erasing disk
state, and failure retaining volatile output.

The other five require non-trace checks and received fresh full scores:
union quorum instead of pairwise intersection, recovery ballot-tie handling,
non-lower promise reads, phase one always using the input value, and omitted
phase-two fairness. Their failures cover the applicable execution,
non-vacuity, trace inclusion/exclusion, bounded refinement, safety, liveness,
and robustness gates. The evidence digests are:

- targeted trace audit:
  `4628fb86f25a6d62ff8a81cfde4dd9a904d28da674d61fad75d87367382442c4`;
- `private/mutants.yaml`:
  `85679dce3ad501e1bd4558e2316fa788af3376eb0c18aa331f7bbb2ad19a0e91`;
- aggregate mutant audit:
  `11ccf57f7f54a762e25941cc3b5fdd469a11cc80c231ef5fed997d37fd5c0f88`.

Recording result digests into `private/mutants.yaml` changed only evidence
metadata and produced the final task digest above. Every audit record retains
both the common evaluated digest and the normalized final digest.

## Final golden results

| Submission | Digest | TLC distinct states across checks | Score SHA-256 |
|---|---|---:|---|
| Direct TLA+ | `sha256:764a4959676ed592a7f51f27b4481a9f88348e47a02fb3dc269f16d94787b61f` | 933,907 | `c1fd071630b49f2a967557adda7ebb5a276bced7375afe77cad44ac07b9f3103` |
| Genuine PlusCal | `sha256:bcdb8d72319242a314d893f94e942b4795b137ea8fbfa2bf99aafb4b54558d7e` | 501,493 | `42bda59e6625b684c18409eb8c1cf1f16f2346dde40763a12fe3d0d847c8ecd4` |

The three exhaustive execution scopes project identically for both
submissions:

| Scope | Generated states | Distinct projected states |
|---|---:|---:|
| edge | 2,069 | 456 |
| small | 5,545 | 1,520 |
| medium | 2,252 | 1,180 |

Four executable fairness/lasso cases cover candidate-declared liveness,
independently required fairness, stable-leader progress, and the expected
counterexample when Finish fairness is omitted.

## Curated semantic boundary

Included:

- the crash-recovery Disk Paxos operational protocol over processors and
  persistent single-writer disk blocks;
- inaccessible-but-noncorrupt disks, pairwise-intersecting disk quorums,
  processor-owned ballot namespaces, recovery, both ballot phases, conflicts,
  crash/recovery actions, and volatile-output erasure;
- historical agreement and validity, write-before-read ordering,
  highest-accepted-ballot adoption, persistence, and conditional
  stable-leader progress.

Excluded:

- source-code recovery, implementation I/O, byte-level disk behavior, torn or
  corrupt writes, Byzantine processors or disks, disk repair, and dynamic
  membership;
- probabilistic, real-time, performance, or unbounded-state claims;
- unconditional termination when leadership or disk accessibility is not
  stable.

The task is a bounded executable abstraction derived from the cited Disk
Paxos paper and the pinned MIT-licensed TLA+ Examples artifact. It does not
claim to reproduce every implementation-level detail of either source.

## Candidate-property diagnostics

Candidate `Liveness` is directly exercised by `candidate-liveness` and the
related temporal/fairness configurations. Candidate `Safety` is independently
executed by `candidate-safety`, while hidden safety remains authoritative.
A controlled submission retaining the reference formula as `ReferenceSafety`
but defining `Safety == FALSE` fails only the safety gate. Its final score
SHA-256 is
`1e97994499a735ddb30f46e32b3c3f7b012e7e8321f70bbf9a63047329259b22`.

## Evidence paths

- `curation/mutants/disk-paxos/final-local-golden-score.json`
- `curation/mutants/disk-paxos/final-local-pluscal-score.json`
- `curation/mutants/disk-paxos/final-local-safety-false-score.json`
- `curation/mutants/disk-paxos/final-local-trace-audit.json`
- `curation/mutants/disk-paxos/final-local-pluscal-trace-audit.json`
- `curation/mutants/disk-paxos/targeted-trace-audit.json`
- `curation/mutants/disk-paxos/final-local-mutant-audit.json`
