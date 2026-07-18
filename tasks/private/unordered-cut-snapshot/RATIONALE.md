# Unordered cut snapshot

## Summary

This task asks the agent to formalize a one-shot distributed snapshot over
reliable but non-FIFO channels.  Application messages carry per-link sequence
numbers.  When a process records its local state, it advertises the sequence
prefix it had sent on every outgoing link.  A receiver may see that cut
advertisement before or after application messages in the advertised prefix,
so it finishes only after all prefix messages have arrived and records exactly
those that arrived after its own local-state event.

## Why selected

Chandy and Lamport's marker algorithm relies on FIFO delivery.  Simply running
the marker algorithm on an unordered channel loses messages that are overtaken
by a marker.  The explicit prefix-cut variant forces an agent to model the
distinction rather than reproducing the familiar FIFO pseudocode.  It also
combines unordered message delivery, local recording, marker propagation,
stable channel-state classification, multi-phase completion, and fairness.

## Key semantic discriminators

The hidden cases include both directions of marker/message reordering.  A
correct model must admit a prefix message delivered after its cut
advertisement, must exclude a post-cut message from the channel snapshot, and
must not finish while an advertised-prefix message is still in flight.
Near-miss models using FIFO queues, marker arrival as completion, a live rather
than frozen sender cut, or receipt time alone are observably different.

## Provenance

The lineage is the Chandy--Lamport distributed-snapshot algorithm, introduced
at ACM SOSP 1985.  The task is a newly authored semantic variant: it preserves
the paper's consistent-cut goal but replaces the FIFO assumption with reliable
unordered delivery and explicit sequence-prefix advertisements.  The need for
additional metadata on non-FIFO channels follows directly from the paper's
statement and use of the FIFO-channel assumption.

The task prose and oracle are new benchmark material.  Names are generic and
the prompt contains no TLA+ fragments or copied pseudocode.

## References

- K. Mani Chandy and Leslie Lamport, “Distributed Snapshots: Determining Global
  States of Distributed Systems,” *ACM Transactions on Computer Systems* 3(1),
  1985. [DOI landing page](https://doi.org/10.1145/214451.214456) and
  [author-hosted PDF](https://lamport.azurewebsites.net/pubs/chandy.pdf).
- Leslie Lamport's publication page for the paper and its historical notes:
  [Distributed Snapshots](https://lamport.azurewebsites.net/pubs/pubs.html#chandy).
