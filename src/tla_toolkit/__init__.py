"""Shared TLA+ toolchain: parsing, module semantics, and the pinned tools.

This package reads TLA+ and runs the pinned TLA+ Tools. It holds no benchmark
policy and no task schema, so it depends on nothing above it. Both the
benchmark and the dataset curator import it.

Read TLA+ declarations, operator arities, and the instantiation graph through
`tla_toolkit.semantics`. Do not match module text with a regular
expression: SANY resolves EXTENDS, INSTANCE substitution, and definition
scope, and a text reader gets all three wrong.
"""
