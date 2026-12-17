"""Data analysis for the paper.

This package turns the audited public records under `records/` into the
numbers, the tables, and the artwork that the paper prints. It reads records
and task packages. It runs no agent and applies no evaluator check.

This package writes the macros and the tables under `records/`. The paper
repository copies them and builds its figures with this package. `tla_agent_bench` and `tla_dataset_curator` produce the
experimental results that this package reads. Nothing in either package
depends on this one.

`cli` exposes the `tlaanalysis` command. Each module answers one question:
`families` for the protocol split, `structure` for the candidate modules,
`inventory` for the source tables, `confirmation` for the repeated-execution
study, `macros` for every printed number, and `figures` for the artwork.
"""
