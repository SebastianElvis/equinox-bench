# Disruptor MPMC contended 120-second diagnostic

The first 120-second retry for the exact upstream two-reader Disruptor profile
overlapped another semantic probe. Two Docker containers each requested eight
CPUs while the run was active. Its bidirectional timeout is therefore frozen
as a non-authoritative contention diagnostic and must not determine promotion
or runtime classification.

The companion attestation pins the diagnostic report hash and records the
overlapping Kafka replication probe. The authoritative retry must use the same
frozen 60-second input only after every other semantic-probe container exits.
