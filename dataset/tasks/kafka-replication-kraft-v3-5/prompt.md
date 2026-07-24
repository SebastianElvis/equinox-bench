# Natural-language formalization task

## Model

Specify Kafka 3.5 data replication for one partition managed by a KRaft
controller. There are `BrokerCount` brokers, a bounded initial replication
factor and ISR, finite record values, and minimum ISR for acknowledged writes.
Use one-based log offsets. Bound disruptive actions—shutdown, fencing, ISR
shrink, and reassignment—by their supplied limit constants.

## State

The controller records broker registrations and fencing, its metadata log, and
authoritative partition metadata: replicas, ISR, leader and epochs, plus
adding/removing replicas. Each broker records lifecycle and incarnation,
metadata-log view, replica role and metadata, log/LEO/high watermark,
leader-epoch start offsets, follower fetch state, and a pending
AlterPartition request. Keep an asynchronous message network, bounded auxiliary
counters, and history variables for sent, acknowledged, committed, and
consumed records.

Initialize an established cluster with broker 1 as leader, an initial replica
set and ISR of configured sizes, empty data logs, one partition metadata
record, and brokers outside the ISR fenced or stale as specified.

## Communication

Registration, AlterPartition, fetch, and response messages are asynchronous
and may become stale. Metadata records reach each broker in order without
explicit fetch messages. Every request carries sufficient broker, leader, and
partition epochs to reject messages from obsolete incarnations or leadership.

## Transitions

- Brokers start with a fresh incarnation, register, and become running only
  after processing the matching response and catching up through their
  registration point.
- The controller may fence or unfence brokers. Brokers apply ordered metadata
  updates and become leader, follower, waiting, or deleted according to the
  latest epochs.
- A leader proposes ISR changes through AlterPartition. The controller accepts
  only a valid leader epoch, broker epoch, replica set, and ISR evolution,
  appends a partition-change record, or returns a precise stale/ineligible
  error. The leader completes or rolls back its pending change from the reply.
- Followers fetch from the current leader. The leader advances follower state
  and high watermark; followers append matching suffixes or truncate at a
  safe leader-epoch point after divergence. Stale requests and responses do
  not mutate replication state.
- A producer writes only to the active leader and uses all-ISR
  acknowledgement. Pending writes fail when leadership is lost.
- Clean and unclean shutdown differ in whether the broker renounces leadership
  and preserves a clean replica state. Reassignment changes adding/removing
  replicas through controller metadata.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Model transient broker shutdown, arbitrary fencing, delayed/reordered messages,
stale epochs, leader changes, ISR shrink, and reassignment. The KRaft
controller itself is abstracted as one correct replicated state machine.

## Fairness

`Liveness` weakly fairly schedules healing actions—startup, registration,
metadata propagation, fetch, AlterPartition processing, and unfencing—but not
new perturbations. `Spec` has no fairness; `LivenessSpec` adds it.

## Properties

Preserve leader and leader-candidate completeness, replication-quorum
superset, partition and metadata log matching, consistent reads, and no global
loss of acknowledged committed records. Liveness requires startup completion,
metadata convergence, write resolution and replication, and reassignment
completion when failures are transient.

## Observable Interface

- Constants: `BrokerCount, InitReplicationFactor, InitIsrSize, Values, MinISR,
  CleanShutdownLimit, UncleanShutdownLimit, FenceBrokerLimit,
  LeaderShrinkIsrLimit, ReassignmentLimit, AvoidLastReplicaStanding`
- Variables: `con_unfenced, con_broker_reg, con_metadata_log,
  con_partition_metadata, broker_state, broker_fetchers, broker_metadata_log,
  partition_status, partition_metadata, partition_data, partition_leso,
  partition_replica_state, partition_pending_ap, messages, aux_broker_epoch,
  aux_ctrs, aux_flo, inv_sent, inv_pos_acked, inv_neg_acked, inv_true_hwm,
  inv_consumed`
- Required operators: `Init, Next, Spec, Liveness, LivenessSpec`
- Required actions: `BrokerStart(b), ReceiveBrokerRegRequest(b),
  ReceiveBrokerRegResponse(b), FenceBroker(b), UnfenceBroker(b),
  ReceiveMetadataUpdate(b), SendAlterPartitionRequest(b),
  ReceiveAlterPartitionRequest(b), ReceiveAlterPartitionResponse(b),
  SendFetchRequest(b), ReceiveFetchRequest(b), ReceiveFetchResponse(b),
  WriteRecordToLeader(b), CleanShutdown(b), UncleanShutdown(b),
  PerformPartitionReassignment`

Names and parameter order are exact. Auxiliary state is allowed.
The candidate semantic entry points are `Init`, `Next`.

## Deliverables

Write an executable `Solution.tla` module implementing this state machine.

## Source record
- https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/kafka_replication_v3_5.tla
- https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kafka_data_replication/kraft/v3.5/README.md
