# Research questions

The paper answers one question: **where does AI stand today on writing a TLA+
specification from a natural-language protocol description?** Every research
question below sharpens that question. The long-term goal of this line of work
is an agent that formalizes a protocol as well as a human expert, so the
questions are written to measure the distance to that goal.

Methodology results (evaluator calibration, token accounting) are not research
questions. They are measurement conditions. State them in the setup and revisit
them only where they change how a score should be read.

## RQ1. What score do current agents achieve?

The headline. Four frontier agent and language-model configurations, six scored tasks, three seeds.
Report pass@1 per agent, and pass@3 where three eligible seeds exist.

This answers "how good is AI at this task today" in one number per agent, with
the caveat that six tasks bound how far the number generalizes.

## RQ2. Which capability fails first?

A score alone does not say what is missing. The check stack is a ladder of
strictness, and each rung asks for more:

1. produce a well-formed submission package;
2. produce a module that SANY parses;
3. produce a state space that TLC exhausts inside the budget;
4. reach every required action, so the specification is not vacuous;
5. admit the intended behavior and exclude the near-miss behavior;
6. satisfy the hidden safety invariants;
7. declare the fairness the protocol needs;
8. differ from every retained behavior mutant.

Report the survival curve across these rungs. The shape of the curve is the
result: an agent that dies at rung 2 cannot write TLA+, while an agent that
dies at rung 5 writes TLA+ that runs but describes the wrong protocol.

## RQ3. Does capability depend on the kind of protocol?

Not every task is equally hard. Report the score by:

- domain: concurrent shared memory against distributed message passing;
- category, using the dataset taxonomy;
- whether the task needs a liveness property, which requires fairness;
- task scale, using the size of the source module and the number of
  observable actions.

This answers "what can AI already do, and what is still out of reach", which is
the question a practitioner asks before trusting an agent on their own
protocol.

## RQ4. How much does the measured score depend on the strictness of the evaluator?

A benchmark score is a property of the evaluator as much as of the agent. Two
comparisons make this concrete.

First, strictness within one evaluator: the check ladder in RQ2 is a sequence of
increasingly strict acceptance criteria over the same submissions. Report the
score at each rung. A paper that reports only "it compiles" and a paper that
reports "it passes hidden mutants" describe the same agent with very different
numbers.

Second, strictness across evaluator designs: four tasks score by bidirectional
refinement against a committed golden spec, and two score with hidden
predicates, audited traces, and retained mutants alone. These are different
acceptance criteria. Report the cohorts separately and compare what each
accepts. A reference-free evaluator needs no reference implementation, so if it
reaches comparable verdicts it is the cheaper design to scale.

## RQ5. How far is an agent from a human expert?

The goal of this line of work. The repository holds independently written
expert submissions for the scored tasks. Score them through the identical check
stack and report the gap.

State the sample honestly: three of the submissions are genuinely independent,
and all three pass every check. That gives a human anchor of 3/3, against which
the agent scores are read. Three submissions cannot estimate a human pass rate;
they establish that the checks are passable by a human and that a failure is
therefore attributable to the agent rather than to an impossible task.

## What the paper must not ask

- Which agent is best overall. Six tasks cannot support a ranking claim.
- Whether agents can write TLA+ in general. Six scored tasks from the most
  public source class do not generalize to the dataset, let alone to TLA+.

## Section plan

| Section | Content |
|---|---|
| 4 Research questions and setup | The five questions, then only the setup that answers them: agents, tasks, cohorts, seeds, budget rule, metrics. |
| 5 Results | One subsection per question. Each ends with the answer. |
| (removed) Analysis | Absorbed into the per-question answers. |
| Limitations | Short. One or two sentences per limitation. |
