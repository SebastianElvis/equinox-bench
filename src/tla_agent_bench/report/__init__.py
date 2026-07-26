"""Aggregate finished runs into reportable numbers.

`runs` reads the `run.json` records and settles eligibility once. `agents`
reports pass@1, pass@3, and a hierarchical bootstrap interval per agent and
model. `milestone` applies the separate three-valued gate classification, in
which an infrastructure failure leaves the denominator.

This package guards no trust boundary, so it re-exports nothing. Import the
submodule you need.
"""
