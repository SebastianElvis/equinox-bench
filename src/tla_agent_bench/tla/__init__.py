"""TLA+ toolchain substrate.

These modules parse TLA+ modules and run the pinned TLA+ Tools. They read no
private evaluator data. Both sides of the trust boundary use them: ``probe``
gives the agent under test SANY and TLC feedback from the public task
package, and the private evaluator runs TLC through ``toolchain``.

This package must not import ``tla_agent_bench.evaluator``.
"""
