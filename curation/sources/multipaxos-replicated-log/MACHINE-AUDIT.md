# MultiPaxos replicated-log machine audit

Status: `local_machine_audited_pending_independent_expert_review`.

## Frozen evidence

- Task digest:
  `sha256:28b38689beb205b96a91e8ad28c8cb1660bfb3e86038defeb2e59ef2f2ac5216`.
- Oracle SHA-256:
  `95d77bccac9f8c5db5900c0f288ee1973d59e17bb31c1d8ace843067ad245c4c`.
- The direct TLA+ oracle and genuine executable PlusCal model pass all ten
  mandatory gates, each exploring 3,470,178 distinct TLC states across the
  evaluator checks.
- All 47 traces validate: 23 positive and 24 negative.
- All 12 retained non-equivalent mutants are machine-distinguished.
- Nine fairness cases cover exact candidate fairness, required fairness, the
  fully fair maximum-ballot path, and six omitted-fairness lassos.
- Controlled `Safety == FALSE` and `Liveness == FALSE` submissions fail only
  their corresponding gates.

The public interface defines exact `Ballot`, `Slot`, `MaybeBallot`,
`MaybeCommand`, `LeaderBallotRecord`, `ReportRecord`, `ProposalRecord`, and
`VoteRecord` aliases. Candidate `Safety` and `Liveness` are checked separately
from the independently stated hidden safety and liveness formulas.

Evidence SHA-256 digests:

- direct final score:
  `a6662b25c1a0563ad9bf52672fb25631122f2084c6af5aa3ffecad720c32cbfa`;
- genuine PlusCal final score:
  `1eaf77b137540f2827b93603e29b6a38289aec6bc5d32bdc16332235ca40ae0b`;
- trace audit:
  `e70cec592305f6c65519c39411b26f34f7863f6e266aa18380a0049922ec9329`;
- normalized mutant audit:
  `e39bcad852d17cec6a91748994bd58a18493053b0f2bde8f0f4da01f36a2228d`;
- fairness audit:
  `ccfa59c7c65025623457a0ba5e5b993215cad3092edca2013abb8b6633cf67b1`;
  and
- property counterfactual audit:
  `2b50482a2d10b514fafa9507b11a2b8ca5b655ba761e7660e4882f8dba054d1d`.

Independent Expert B review has not been performed and is not claimed.
