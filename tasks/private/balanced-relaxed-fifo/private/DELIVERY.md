# Scored-delivery redaction requirement

This private repository package uses descriptive curation identifiers. They
are not part of the scored agent input.

Before any official run, the delivery service must:

- map `balanced-relaxed-fifo` to an opaque immutable task ID;
- omit the lineage `d-choice-balanced-operations-queue`, source ID, paper
  title, venue, authors, links, and descriptive repository path;
- expose only `prompt.md`, public finite configurations, allowed local
  libraries, and generic deliverable paths inside the sandbox;
- exclude `RATIONALE.md`, `private/`, `curation/`, source registries, related
  work, oracle submissions, and Git metadata from the sandbox; and
- record the private opaque-to-provenance mapping outside agent-visible
  trajectories and result bundles.

The task is not contamination-resistant for official scoring until an
integration test confirms this redacted view.

