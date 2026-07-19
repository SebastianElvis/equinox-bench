# Paxos task fact sheet

This task models one-decree Paxos with three explicit message phases plus
learning. It was selected as a recognizable but semantically discriminating
public development task: syntax-only models often miss the highest prior
accepted ballot rule, promise monotonicity, quorum intersection, or the
difference between a proposed and chosen value.

The exact source, paper, license, finite scopes, assumptions, exclusions, and
selection scores are recorded in
`curation/fact-sheets/paxos-single-decree.yaml`. Direct pinned reference links
and local file digests are also recorded in `SOURCE_AUDIT.md`.

The public evidence comprises 22 positive and 22 negative traces, 12
machine-killed semantic mutants, three finite configurations, and eight
fairness/lasso cases. Both the direct-TLA+ and PlusCal golden submissions pass
the same ten mandatory gate families.

Prompt version 1.1 publishes the exact `Ballot`, `MaybeValue`,
`PromiseRecord`, `ProposalRecord`, and `AcceptedRecord` aliases. The private
evaluator has 20 configurations, including independent execution of the
candidate-authored `Safety` and `Liveness` operators. Hidden properties remain
authoritative.
