# Byzantine Paxos observable-contract refreeze

Status: `machine_audited_pending_blind_reconstruction`.

## Contract repair

Prompt version 1.1 publishes the exact public aliases that the private checker
already used:

- `Ballot == 0..MaxBallot`;
- `Acceptor == Good \cup Faulty`;
- `RelayRecord == [bal : Ballot, val : Value]`;
- the total seven-field `Message` record with exact quoted tags `"1a"`,
  `"1b"`, `"1c"`, `"2av"`, and `"2b"`.

`tlabench lint-contract tasks/dev/byzantine-paxos` reports `valid: true`,
four checked type definitions, six checked observable variables, and zero
issues. The candidate-API independence audit also passes.

The strict committed validator additionally exposed legacy free-form mutant
kind labels. Those metadata labels were normalized to the benchmark's enum
before semantic re-audit.

Targeted re-audit then showed that two historical mutations—the partial
relay-ballot weakening and the ballot-fence-only vote weakening—survived both
the complete 40-trace basis and a full scorer. They were not falsely retained.
They were replaced at the same protocol sites by explicit dropped-guard
mutations (no relay-history fence, and no vote ballot/certificate guards);
their declared negative witnesses now distinguish them directly.

## Frozen evaluator

- Local harness base commit: `8437e40`.
- Historical networkless evaluator image, from the preceding contract refreeze:
  `tla-agent-bench@sha256:fa143043805f366c4ff75e892e727fea38646811cec28e4d952fcc4027850347`.
- Final task digest:
  `sha256:a3aa2cfadfb86795ad2d2eb157243a494eaeaa6bdf6dc53334e3c6da61128e3f`.
- Direct submission digest:
  `sha256:7923bcbbe3b28db6bc9265eb6f088f8f397802e26cf768cb3c718153202e9920`.
- PlusCal submission digest:
  `sha256:d68d3bf0b00f84a90e16c56ad1a8130501a6acceefc0d618f9263b45f9d7c6a3`.

The image evidence remains historical because this milestone was explicitly
run without Docker. All evidence below was regenerated locally against the
same final task digest. A parent milestone can repeat the two golden scores in
the pinned networkless image without changing the task.

## Results

Both the direct TLA+ golden and genuine translated PlusCal golden pass all ten gates:
package/build, execution, non-vacuity, positive inclusion, negative
exclusion, under-specification, over-specification, safety, liveness-scope,
and robustness.

- Trace basis: 20 positive plus 20 negative witnesses; 40/40 machine
  validated with per-witness replay digests.
- Retained mutants: 14/14 were re-executed after the candidate-safety
  refreeze and machine distinguished by their declared witness; kill rate
  1.0. Fourteen fresh mutant-as-oracle trace-audit JSON files preserve the
  results.
- Liveness/fairness: not applicable. This source task is intentionally
  safety-only.

The safety gate now has two independent checks: the authoritative
`HiddenSafety` oracle and a separate exhaustive check of candidate-authored
`Safety`. Both direct and PlusCal goldens pass 2/2 safety checks. A controlled
submission changing only `Safety` to `FALSE` passes the other nine gates and
the hidden-safety check, while failing candidate safety; its only failed gate
is `safety`. The task is safety-only, so a `Liveness == FALSE`
counterfactual and fairness lassos are correctly inapplicable rather than
invented.

## Evidence

- `curation/mutants/byzantine-paxos/direct-final-score.json`
- `curation/mutants/byzantine-paxos/pluscal-final-score.json`
- `curation/mutants/byzantine-paxos/trace-audit-final.json`
- `curation/mutants/byzantine-paxos/safety-false-score.json`
- `curation/mutants/byzantine-paxos/property-counterfactuals.json`
- `curation/mutants/byzantine-paxos/fairness-audit.json`
- `curation/mutants/byzantine-paxos/mutant-audit-final.json`
- `curation/mutants/byzantine-paxos/mutant-final-results/*.json`
- `curation/mutants/byzantine-paxos/validation-summary.json`

The two `*-full-score.json` files in that directory preserve the evidence
that the superseded historical mutations survived and therefore were not
retained unchanged.
