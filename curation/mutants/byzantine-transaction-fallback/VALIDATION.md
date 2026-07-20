# Refreeze validation

Final normalized task digest:
`sha256:adc0282a11dbbfd0b79af6ab7da34dd93aa0af262b16b1d3655ec42ad9591027`.

## Direct TLA+

The canonical direct submission passes all ten mandatory gate families both
locally and in the pinned network-disabled evaluator image:

- local aggregate TLC distinct states: `2,883,473`;
- Docker aggregate TLC distinct states: `2,883,473`;
- submission digest:
  `sha256:acebd1a7b7b00b55d364c2622b2d5c793ccc23e7d36d23a0f3bfe51ad711c2e7`;
- evaluator image:
  `tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.

The canonical private oracle and the golden submission are byte-for-byte
identical at SHA-256
`acdf6d87d2d3523e32cde4d53f2e4db41147155d1dc3f2f3bc62f5d4c876b3d1`.

## Evidence

- evaluator API: 27 configurations load against `Check.tla`;
- contract lint: 19 variables and four named types pass;
- projected traces: 51/51, comprising 27 positive and 24 negative witnesses;
- retained mutants: 15/15 killed at the pre-normalized evidence digest
  `sha256:8d2e78eee16a50632d38cef9504c5b712caabbc790c4b65898c1798f766c3f8b`;
- fairness cases: five, including three distinct omitted-stage lassos and
  completely unfair stuttering.

Audit normalization changes only recorded evidence fields. The final direct
local and Docker scores agree on the normalized task digest and state count.

## Property controls

The `safety-false` package sets only the candidate `Safety` operator to
`FALSE`; it fails only the safety gate. The `liveness-false` package sets only
the candidate `Liveness` operator to `FALSE`; it fails only the liveness gate.
Both controls were scored at the final normalized task digest. This confirms
that neither candidate-authored property is silently ignored or mixed with the
other property family.

## PlusCal

No PlusCal all-gates result is claimed. The pinned translator machine probe
generates `CollectVote(self)` for a process identifier carrying `t`, `s`, and
`d`, rather than the required public `CollectVote(t, s, d)`. The exact action
API blocker and reproduction command are recorded in `PLUSCAL-BLOCKER.md`.
