# Ideas

## Initial Ideas

### H1: Semantic tests sharply reduce apparent NL-to-TLA+ success

- **Statement:** Fewer than 40% of frontier-agent outputs that pass SANY and TLC
  also pass private positive/negative trace discrimination and non-vacuity
  gates.
- **Success condition:** The conditional semantic pass rate is below 40% for
  both target frontier agents across at least 100 tasks.
- **Failure condition:** Either agent reaches at least 40% under the fixed
  pass@1 protocol.
- **Priority:** High.
- **Rationale:** This determines whether verifier acceptance is substantially
  overstating protocol-modeling ability.

### H2: Liveness and fairness form a distinct difficulty axis

- **Statement:** Holding protocol family and prose length approximately
  constant, tasks requiring correct fairness-sensitive liveness properties have
  at least a 15-point lower pass rate than safety-only tasks.
- **Success condition:** The paired difference is at least 15 percentage points
  with a bootstrap confidence interval excluding zero.
- **Failure condition:** The difference is smaller or statistically
  indistinguishable from zero.
- **Priority:** High.
- **Rationale:** TLA+'s temporal semantics should be central rather than an
  optional add-on.

### H3: Fault-model assumptions are a major source of semantic error

- **Statement:** Protocol pairs differing only in crash/Byzantine, timing, or
  authentication assumptions cause at least 25% of otherwise successful agents
  to generate behaviorally indistinguishable models.
- **Success condition:** At least one quarter of paired outputs fail hidden
  distinguishing traces or threshold constraints.
- **Failure condition:** Fewer than one quarter collapse the paired models.
- **Priority:** High.
- **Rationale:** Understanding the system model is essential to distributed
  protocol specification.

### H4: Composition is harder than protocol length alone predicts

- **Statement:** Multi-phase or layered protocols have a lower semantic pass
  rate than single-phase protocols after controlling for prose and reference
  model size.
- **Success condition:** Composition remains a significant negative predictor
  in a preregistered logistic model.
- **Failure condition:** Its effect disappears after controlling for size.
- **Priority:** High.
- **Rationale:** Cross-phase invariants and message/state dependencies are a
  likely source of durable difficulty.

### H5: Surface paraphrases expose brittle modeling

- **Statement:** At least 20% of tasks solved under one wording receive a
  different semantic verdict under an equivalent paraphrase or participant
  renaming.
- **Success condition:** Paired flip rate is at least 20%.
- **Failure condition:** Paired flip rate is below 20%.
- **Priority:** Medium.
- **Rationale:** A benchmark should measure protocol understanding rather than
  memorized TLA+ templates or terminology.
