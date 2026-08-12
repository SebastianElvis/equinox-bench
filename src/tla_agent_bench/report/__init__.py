"""Aggregate finished runs into reportable numbers.

`runs` reads the `run.json` records and settles eligibility once. `agents`
reports pass@3 and a task-clustered interval per agent and model. `milestone`
applies the separate three-value check classification. An infrastructure
failure leaves the denominator in that classification.

This package guards no trust boundary, so it re-exports nothing. Import the
submodule you need.
"""
