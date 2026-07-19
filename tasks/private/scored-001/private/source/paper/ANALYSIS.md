# Paper analysis: Universal Wait-Free Memory Reclamation

## Metadata

- Authors: Ruslan Nikolaev and Binoy Ravindran
- Venue/year: PPoPP 2020
- arXiv: <https://arxiv.org/abs/2001.01999>
- Artifact: <https://github.com/rusnikola/wfe>

## Problem statement

Hazard-era protection repeatedly reads a pointer and the global era until the
era is stable. Concurrent era increments can make that loop unbounded, so
composing it with a wait-free data structure loses wait-freedom. The paper
turns the bounded fast-path failure into a tagged, published slow-path request
that era-incrementing threads must help before advancing the era.

## System model

- Fixed, bounded number of shared-memory threads.
- Sequential consistency in the paper pseudocode; the implementation uses
  explicit C++ memory orders for weaker machines.
- Wait-free fetch-and-add and wide compare-and-swap are assumed.
- Eras are wide monotone integers; zero/infinity is reserved as “no
  reservation.”
- Programs are well behaved: they allocate through the scheme, protect before
  hazardous dereference, retire only after logical removal, and clear
  reservations when protection ends.
- No crash, Byzantine behavior, OS signaling, or probabilistic scheduler is
  part of the proof model.

## Construction

Each application reservation contains an era and a monotonically increasing
slow-cycle tag. A bounded fast path publishes the current era until it observes
a stable era. On exhaustion, the caller increments a start counter, publishes
the pointer location, parent allocation era, and a pending result marked by the
current tag.

Before incrementing the global era, another thread scans pending results and
helps them. It temporarily reserves the parent era, repeatedly reserves the
candidate handoff era and rereads the pointer until the era is stable, then
publishes the pointer/era result and attempts to advance the caller's normal
reservation and tag. The caller either cancels its own request after a stable
read or consumes the helper result, increments the end counter, and returns.

Cleanup uses two special helper reservations and an ordered scan. It first
checks normal reservations and the parent-helper reservation, samples the
end/start counters, and—if a request could overlap the scan—checks the
handoff-helper reservation and normal reservations again.

## Key results

The paper states:

1. “get_protected() is wait-free bounded.”
2. “alloc_block() is wait-free bounded.”
3. “retire() is wait-free bounded.”
4. “WFE’s cleanup() is safe for memory reclamation.”

The proof bounds the requester and helper retry loops by the number of
in-flight threads, bounds the reservation-update retry by two iterations, and
uses matching reservation/write and cleanup/read order for the parent and
handoff safety lemmas.

## Finite benchmark scope

The benchmark keeps the protocol mechanisms needed by those arguments:
normal era/tag reservations, bounded fast attempts, tagged pending results,
start/end counters, two special helper reservations, help-before-advance,
object birth/retire eras, and the ordered cleanup decision.

The artifact allocates `he_num` indexed normal reservation slots per thread
(`reservations[tid].slot.ui[index]` in `WFETracker.hpp`). The oracle therefore
does not collapse multiple protected objects into one mutable era: it uses a
fresh `reservationEra` for the current operation and retains a distinct
`protectedEra[thread][obj]` for every completed held object. A focused
two-operation scope exhaustively checks that changing the current slot cannot
invalidate an already-held parent's lifespan reservation.

It abstracts pointer locations to a requested object identity and returns no
object if that identity has already been retired before a helper obtains it.
It models bounded indexed application reservations, no address reuse, bounded
monotone eras, and at most a small finite number of operations. Atomic
fetch-and-add and wide compare-and-swap become atomic TLA+ actions. These
choices preserve the safety/progress interactions under test while excluding
data-structure-specific pointer mutation and weak-memory claims.

## Risks and discriminators

- Advancing the era before helping a published request destroys the bounded
  retry argument.
- Omitting or reusing the slow-cycle tag admits stale helper completion.
- A helper must reserve the parent before reading the protected location and
  reserve the handoff era before publishing the result.
- Cleanup must respect the two-pass ordering and the start/end snapshot.
- A reservation conflicts with an object's entire inclusive birth-to-retire
  era interval.
- Liveness is about already-started bounded protocol work, not fairness for
  starting new application operations.
