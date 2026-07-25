"""Run modes: how the harness turns a task into one supervised agent run.

Every mode shares `spine`. The modes differ in the claim they may make:

- `scored` validates a released task package and applies the oracle. Its
  record can claim `official_pass`.
- `diagnostic` runs an intake task and applies the build probe only. Its
  record pins `official_pass` to `None`. A bounded execution is not semantic
  validation.

`batch` plans and executes many diagnostic slots.

This package guards no trust boundary, so it re-exports nothing. Import the
submodule you need.
"""
