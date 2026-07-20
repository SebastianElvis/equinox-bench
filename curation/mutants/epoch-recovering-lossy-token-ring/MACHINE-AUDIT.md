# Epoch-recovering lossy token ring: machine audit

## Frozen package

- Final task digest:
  `sha256:e2adb924f2337bcdcb797950af9b660aa29fe5a5eecea23b6c2cff742600bcb4`
- Direct submission digest:
  `sha256:52ce3417fcec4f2470fff263d1bbf6bec74bb8d55205c74e0d41b9ce8ea9ced4`
- PlusCal submission digest:
  `sha256:e832ad551d48b53c54f2c501ef692f7f8fd9ab49ce61772cf15a8e76954652ea`

The direct TLA+ submission passes all ten mandatory gates locally and in the
pinned networkless image with 1,601 aggregate completed-exhaustive states. The
genuine translated PlusCal submission passes the same ten gates locally and
in the pinned image with 1,515. Its public action operators are transparent
single-call adapters over distinct `PC*` generated labels, using injective
tagged process identifiers as required by the benchmark's PlusCal interface
policy.

## Distinguishing evidence

- 20 positive and 20 negative projected traces are machine-validated.
- All eight required actions are reachable.
- Four fairness/lasso cases distinguish complete progress from omitted send,
  delivery, or timeout fairness.
- Fourteen retained mutants are killed, for a 100% kill rate.
- Every normalized mutant-audit record names the final task digest above.
  Its `evaluated_task_digest` is the clean pre-normalization package
  `sha256:9b82371a93bc94ebb7c6e114bed857f623eb18c79708c343de69eae26952b71f`,
  as required by the recorder's pre/post evidence-metadata convention.
- The hidden evaluator API audit succeeds without depending on oracle-only
  helper operators.

## Scope

This is an expert-authored finite semantic variant, not a transcription of
Dijkstra's self-stabilizing ring. The source references establish the
reliable-token lineage and recovery motivation. The benchmark prompt is
authoritative for lossy delivery, bounded absence detection, epoch fencing,
the loss-free final epoch, and the stated fairness boundary.

Pinned networkless-Docker evidence:

- direct score SHA-256:
  `e8420eed3b219554e1640cd4bc4c78d0c6c8970c750ec61314ca3619b5d0fa5f`;
- PlusCal score SHA-256:
  `11301e6c397f29903cf1f94a93396a1d9fa6921c923494e90783f0966ec7c370`.

Both use evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with networking disabled and four TLC workers.
