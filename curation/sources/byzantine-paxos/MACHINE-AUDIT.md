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

- Harness source commit: `112cdd3`.
- Networkless evaluator image:
  `tla-agent-bench@sha256:fa143043805f366c4ff75e892e727fea38646811cec28e4d952fcc4027850347`.
- Final task digest:
  `sha256:de8b9e4beb461253e417f2a7a920b88924793efcc455f44c854906dcfe68b3a0`.
- Direct submission digest:
  `sha256:7923bcbbe3b28db6bc9265eb6f088f8f397802e26cf768cb3c718153202e9920`.
- PlusCal submission digest:
  `sha256:d68d3bf0b00f84a90e16c56ad1a8130501a6acceefc0d618f9263b45f9d7c6a3`.

The image was rebuilt from committed harness source because the preceding
image predated public `observable.type_definitions` support. Both final score
runs used the new image's exact digest with Docker networking disabled.

## Results

Both the direct TLA+ golden and translated PlusCal golden pass all ten gates:
package/build, execution, non-vacuity, positive inclusion, negative
exclusion, under-specification, over-specification, safety, liveness-scope,
and robustness.

- Trace basis: 20 positive plus 20 negative witnesses; 40/40 machine
  validated with per-witness replay digests.
- Retained mutants: 14/14 machine distinguished by the declared witness;
  kill rate 1.0. Fourteen individual mutant-as-oracle trace-audit JSON files
  preserve the machine results and `mutants.yaml` records their exact file
  digests.
- Liveness/fairness: not applicable. This source task is intentionally
  safety-only.

The authoritative safety gate checks the independent `HiddenSafety`.
Candidate-authored `Safety` remains required by the public interface, but
there is no separate candidate-property quality diagnostic or
`Safety == TRUE` counterfactual in this milestone. That is recorded as a
follow-up gap rather than silently treated as complete.

## Evidence

- `curation/mutants/byzantine-paxos/golden-docker-score.json`
- `curation/mutants/byzantine-paxos/pluscal-docker-score.json`
- `curation/mutants/byzantine-paxos/trace-audit.json`
- `curation/mutants/byzantine-paxos/audit.json`
- `curation/mutants/byzantine-paxos/mutant-trace-results/*.json`

The two `*-full-score.json` files in that directory preserve the evidence
that the superseded historical mutations survived and therefore were not
retained unchanged.
