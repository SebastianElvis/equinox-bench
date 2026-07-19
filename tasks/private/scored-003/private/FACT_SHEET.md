# Curator fact sheet

- Source: https://doi.org/10.4230/LIPIcs.OPODIS.2022.5
- Artifact: https://github.com/galisheffi/EEMARQ
- Revision: `eb016e508308384b62fb2b071ed1dd8d88386169`
- Paper license: CC BY 4.0
- Artifact rights: no license grant; inspected but not copied
- Mechanisms: successor-copy trim, immutable prior history, helped timestamp
  installation, range timestamp traversal, VBR birth/version validation,
  operation and post-mark rollback checkpoints
- Progress: safety-only benchmark; no universal completion obligation
- Caveat: paper Section 3.3 permits repeated range rollback after prior-target
  reuse; TLC reproduced this starvation pattern
- Excluded: external index, weak memory, probabilistic progress, unbounded pool
