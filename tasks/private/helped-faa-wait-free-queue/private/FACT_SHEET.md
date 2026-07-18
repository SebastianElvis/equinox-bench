# Private fact sheet

- **Task:** `helped-faa-wait-free-queue`
- **Lineage:** FAA fast-path/slow-path helped wait-free FIFO queue
- **Domain:** shared-memory concurrency
- **Venue:** PPoPP 2016
- **Artifact:** MIT-licensed authors' implementation
- **Difficulty:** expert
- **Phases:** begin, FAA reservation, fast attempt, request announcement,
  helper claim, helper reservation, cell installation, helper completion,
  requester return
- **Safety focus:** FIFO prefix settlement, permanent skips, justified empty
  returns, single request ownership, installed-request evidence
- **Liveness focus:** every started operation completes under separately
  stated weak-fair obligations
- **Finite abstraction:** one operation per thread, bounded array prefix,
  no allocation or reclamation
- **Expected evidence:** 23 positive traces, 22 negative traces, 13 retained
  mutants, and five fairness cases (one positive and four distinguishing
  negative lassos)
- **Outstanding review:** independent source/model review, adjudication,
  blind reconstruction, lexical leakage audit
