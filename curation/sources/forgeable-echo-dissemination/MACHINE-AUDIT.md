# Forgeable-identity threshold dissemination machine audit

Status: `local_and_pinned_docker_machine_audited_pending_independent_expert_review`.

## Frozen evidence

- Final task digest:
  `sha256:8b0d9dbd74b2b6c092616224cb0cab414ed4509957f4f47e5ec6436b0aade75d`.
- Oracle SHA-256:
  `448fd5273bb48feeb0c131d80cc73238680fbaf9bcea0ac9e7eb16fc96c68953`.
- Evaluator image:
  `tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
- Direct submission digest:
  `sha256:ec93f1b196c7f8a7a62848b129bd7a43c625149546a10faa05991c913dd2901c`.
- Genuine translated PlusCal submission digest:
  `sha256:ae872bb725e7e49e4126b2c619661f97f35b2d785fe8d81a6b385ace204fbf2b`.

Direct TLA+ and genuine translated PlusCal each pass all ten mandatory gates
both locally and in the pinned networkless Docker image. Each mode reports
774,437 aggregate distinct TLC states. The evaluator API audit passes all 11
hidden configurations.

All 40 witnesses validate: 20 positive and 20 negative. The negative corpus
includes a sequence in which one faulty actual source first forges two
distinct claimed identities and a repeated claim is then rejected. All 13
retained mutants are machine-distinguished, for a 100% kill rate. Four
fairness cases cover full fairness, no fairness, omitted genuine-receipt
fairness, and omitted delivery fairness.

The PlusCal artifact keeps observable updates in translator-generated label
actions. Public actions use transparent injective adapters, and an auxiliary
fair generated process duplicates exactly the genuine
`ReceiveEcho(receiver, source, source)` projected transition. Faulty-source
injections remain nonfair.

## Evidence file SHA-256 digests

- direct local score:
  `a7c501dee8e4cf8fcf337a3cf4a946370811ae450e776ea6c2a3f044d5c6d41f`;
- PlusCal local score:
  `0879b03c5a02ab75dfab019fb7fc0794f45245aaa952e3494aa20d4639bed8fb`;
- direct pinned-Docker score:
  `c4a2fadb494554210e78095a55d4e1018b95cd5e0e77b88ee9d54710207857a2`;
- PlusCal pinned-Docker score:
  `ad79c5670184d627dea264d384c1e2c3c1d1b4f957b20bf2d8a4c5be98716dd8`;
- trace audit:
  `790d8385b6fc9e8e4e92c190d21dd040e2619bc0869eabc46a7399bf16accf30`;
- mutant audit:
  `5f8de3708433faf182be4114e47cc33b54bd998771ba2242bb782fa6e0fd712a`.

Independent Expert B review has not been performed and is not claimed.
