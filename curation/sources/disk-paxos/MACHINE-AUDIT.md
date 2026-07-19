# Disk Paxos machine audit

Status: `machine_audited_pending_blind_reconstruction`.

## Frozen package

- Prompt version: `1.1`.
- Mutant-evaluation task digest:
  `sha256:fe7cdfbc2a0596266df23ba31268c088a50cc88537c8449305cd9fa1860eb72c`.
- Final task digest:
  `sha256:59b73c44b7897b5f58a543e0fde3b655a8e9bfa774f1f958a2ccdff19f3935d7`.
- Networkless evaluator image:
  `tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
- Both final golden scores used the official Docker wrapper with networking
  disabled and `--workers 8`.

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
  `1498af4830984a827a48231cbcf8532ca63f4fc7585d8843a489ae23a5aec4dd`;
- aggregate mutant audit:
  `829c97117ef565a0e193aeed5164438e57b71bbe066fa29ac7ce808a4252743f`.

Recording result digests into `private/mutants.yaml` changed only evidence
metadata and produced the final task digest above. Every audit record retains
both the common evaluated digest and the normalized final digest.

## Final golden results

| Submission | Digest | TLC distinct states across checks | Score SHA-256 |
|---|---|---:|---|
| Direct TLA+ | `sha256:764a4959676ed592a7f51f27b4481a9f88348e47a02fb3dc269f16d94787b61f` | 862,104 | `16edc8a9aff85689a7f7a9d7ba9eaa055c444536a7398a2c8d334f70647dcbe0` |
| Genuine PlusCal | `sha256:bcdb8d72319242a314d893f94e942b4795b137ea8fbfa2bf99aafb4b54558d7e` | 435,864 | `579e847b7d15cbc4f6cce58fa0e8260f389b77247faf81b32d3afe2f6dc92234` |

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

## Candidate-property diagnostic gap

Candidate `Liveness` is directly exercised by `candidate-liveness` and the
related temporal/fairness configurations. Hidden safety remains authoritative,
so `Safety == TRUE` cannot make an incorrect protocol pass, but this milestone
does not include an independent candidate-`Safety` property-strength
diagnostic. That diagnostic gap is recorded explicitly and does not weaken
the hidden correctness verdict.

## Evidence paths

- `curation/mutants/disk-paxos/golden-final-score.json`
- `curation/mutants/disk-paxos/pluscal-final-score.json`
- `curation/mutants/disk-paxos/trace-audit.json`
- `curation/mutants/disk-paxos/targeted-trace-audit.json`
- `curation/mutants/disk-paxos/audit.json`
