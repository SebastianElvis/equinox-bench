"""Data analysis for the paper.

This package turns the audited public records under `paper/records/` into the
numbers and the artwork that the paper prints. It reads records and task
packages. It runs no agent, applies no evaluator check, and writes no record.

`tla_agent_bench.report` is the other half of the split. That package
aggregates finished runs for the command-line interface, so the product
depends on it. Nothing in the product depends on this package.

One module answers one research question, and `macros` renders all three.
"""
