# Paper analysis: Vertical Paxos and Primary-Backup Replication

## Metadata

- **Authors:** Leslie Lamport, Dahlia Malkhi, and Lidong Zhou
- **Venue/year:** PODC 2009
- **DOI:** [10.1145/1582716.1582783](https://doi.org/10.1145/1582716.1582783)
- **Author PDF:** [corrected manuscript](https://lamport.azurewebsites.net/pubs/vertical-paxos.pdf)

## Problem and construction

Vertical Paxos permits reconfiguration while agreement on an individual
state-machine command is still in progress. It separates configuration choice
from ordinary Paxos roles through a configuration master. Configurations
define read and write quorums; activation must preserve the information needed
by later rounds. Vertical Paxos I performs state transfer before making a new
configuration active. Vertical Paxos II exploits complete configurations and
delays some transfer work.

## System model relevant to this benchmark

- Processes communicate by messages in an asynchronous model.
- The fault model is non-Byzantine process failure; the paper discusses
  processes that stop and may later be replaced during reconfiguration.
- A configuration supplies acceptors and quorum systems. Correctness relies on
  the required read/write intersection relation rather than on majority
  cardinality alone.
- An auxiliary master chooses configurations and is assumed to do so
  consistently.
- The paper's central safety concern is preserving an earlier chosen value
  across rounds and configuration changes.

The paper is not a crash-recovery storage protocol specification, does not
prescribe the benchmark's seven actions, and does not use the benchmark's
single coordinator-state abstraction.

## Relevance to the benchmark

The benchmark retains three source-level ideas:

1. configuration epochs fence protocol state;
2. activating a new configuration requires recovering information from the
   relevant old configuration; and
3. the new configuration must receive the carried value before activation.

It deliberately replaces general quorum systems with finite strict
majorities, removes the master, models a single decree, makes accepted pairs
explicit persistent storage, and adds crash/recovery actions. Its fairness
formula is newly authored for bounded TLC evaluation. Therefore provenance is
**expert-designed and paper-informed**, not artifact-backed.

## Curation risks

- Calling the task “Vertical Paxos” would overstate fidelity.
- Majority intersection in this task is a specialization, not the paper's
  general quorum formulation.
- Crash recovery and durable accepted arrays are benchmark modeling choices.
- Conditional liveness under a stable phase-relevant quorum is not claimed as
  a verbatim theorem from the paper.
