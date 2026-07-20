# Helped FAA queue refreeze

Date: 2026-07-20

## Frozen result

The exact-contract direct TLA+ package is machine-validated at normalized task
digest
`sha256:471d5aad3b1fe2ae60477db049b8304697f5449c1810dff6225484cbc76609ec`.
The local and pinned networkless-Docker scores use submission digest
`sha256:89dd0ed162be52193adcb9da07bf32debe1b51aea9aeca43ea42478824b21aca`
and pass all ten mandatory gates.

The refreeze validates:

- all 45 hidden traces: 23 positive and 22 negative;
- all 13 retained mutants, freshly killed at the common pre-normalization
  digest
  `sha256:4f080a8c2e064e37fd7a965d9276f6763da22f082e2e56d6055c21a7de1be0df`;
- all five fairness/lasso cases;
- all 22 evaluator configs against the exact public API;
- a false candidate `Safety`, which fails only the safety gate; and
- a false candidate `Liveness`, which fails only the liveness gate.

The local and Docker runs have identical task/submission digests and gate
verdicts. Parallel reachability searches may discover a witness after
different numbers of states, so state counts are diagnostic rather than a
parity requirement.

## Defect found and repaired

The three public configs originally declared `INVARIANTS TypeOK Safety`.
The evaluator's refinement-wrapper config normalization recognizes singular
`INVARIANT` declarations. This caused `Safety == FALSE` to leak into the
over-specification check. Each public config now has separate singular
`INVARIANT TypeOK` and `INVARIANT Safety` lines. All traces, mutants, property
controls, and golden scores were regenerated after that repair.

## PlusCal status

No PlusCal package is claimed. The pinned translator probe in
`pluscal-signature-probe/SignatureProbe.tla` demonstrates that a process label
carrying enqueue parameters translates to `BeginEnqueue(self)`, while the
contract requires `BeginEnqueue(p, v)`. The same mismatch affects the
two-parameter helper actions. Exact parity therefore requires handwritten
post-translation action relabelling, which is outside the genuine-PlusCal
criterion. See `PLUSCAL-BLOCKER.md`.

## Provenance

The task derives from Yang and Mellor-Crummey, “A Wait-Free Queue as Fast as
Fetch-and-Add,” PPoPP 2016:
<https://doi.org/10.1145/2851141.2851168>. The authors' MIT-licensed artifact is
pinned at commit `d41ec16e5169c864e5fdbe05e1988358bd335fa0`:
<https://github.com/chaoran/fast-wait-free-queue>.
