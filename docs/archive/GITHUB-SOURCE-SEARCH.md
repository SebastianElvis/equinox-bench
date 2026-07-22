# GitHub source search

## Purpose

This search finds public repositories that may contain useful TLA+ benchmark
sources. It is wider than the official TLA+ Examples repository. It includes
small research repositories and TLA+ directories inside large production
projects.

Discovery is not admission. A repository found by this search does not count
toward the 150-task target. A task counts only after it passes every rule in
[`SOURCE-ADMISSION.md`](SOURCE-ADMISSION.md).

## Search method

The repeatable search is implemented by
[`scripts/discover_github_tla_repositories.py`](../scripts/discover_github_tla_repositories.py).
It uses these GitHub searches:

1. repositories whose primary language is TLA;
2. `.tla` files containing `MODULE`;
3. `.cfg` files containing `SPECIFICATION`;
4. `.cfg` files containing `INVARIANT`;
5. `.cfg` files containing `PROPERTY`.

The first search finds focused TLA+ repositories. The second finds TLA+ inside
repositories written mainly in another language. The three configuration
searches give extra weight to projects that may already contain executable
finite models and correctness checks.

GitHub permits ten code-search requests per minute. One result page contains
at most 100 results. The script therefore requests 700 module-file results and
100 results for each configuration query. This uses the ten-request budget in
one run. The separate repository search requests 1,000 results.

Run it with:

```sh
python3 scripts/discover_github_tla_repositories.py \
  --limit 1000 \
  --generated-at 2026-07-21
```

The 2026-07-21 run found 1,427 unique repositories. It completed all five
queries. Of these repositories, 589 had a matched file path in the returned
code-search sample and 191 appeared in more than one query. The full result is
stored in
[`registry/github-tla-repository-discovery-v1.yaml`](../registry/github-tla-repository-discovery-v1.yaml).

## Limits

This registry is a large candidate pool, not a complete index of GitHub.
GitHub caps each query and controls result ordering. Files that use unusual
names or config styles may not appear. Forks, archived projects, missing
licenses, and duplicate algorithm lineages can also appear.

The search therefore supports, but does not replace, targeted searches for
known production systems, research artifacts, concurrency libraries, and
conference papers. Negative audit results remain in the registry so that a
project can be checked again after an upstream change.

## Audit flow

Candidate processing has four fail-closed levels:

1. `discovered`: found by search, with no readiness claim;
2. `static-qualified`: license, files, dependencies, finite config,
   properties, and documentation are present at a pinned commit;
3. `runtime-verified`: SANY loads and TLC completes the selected upstream
   finite model within the screening limit;
4. `admitted`: the runtime-verified source is relevant, independent, and can
   support a self-contained natural-language prompt.

Only the fourth level fills a scored slot. We do not add missing transitions,
invariants, or finite bounds to make a candidate pass.

The first strict audit results are in
[`GITHUB-SOURCE-AUDIT-2026-07-21.md`](GITHUB-SOURCE-AUDIT-2026-07-21.md).
