from __future__ import annotations

from collections import deque
from collections.abc import Callable, Hashable
from functools import lru_cache
from typing import Any

from .tlc_values import value_key
from .trace_basis import RawEdge, RawGraph


def _observable_tuple(
    state: dict[str, str],
    variables: list[str],
    key: Callable[[str], Hashable],
) -> tuple[Hashable, ...]:
    missing = [name for name in variables if name not in state]
    if missing:
        raise ValueError(
            "TLC state omits observable variables: " + ", ".join(missing)
        )
    return tuple(key(state[name]) for name in variables)


def observable_trace_inclusion(
    source: RawGraph,
    target: RawGraph,
    variables: list[str],
    *,
    allow_stuttering: bool,
    max_product_states: int = 1_000_000,
) -> dict[str, Any]:
    """Check finite weak trace inclusion with hidden target state.

    The search keeps one concrete source state and the complete set of target
    states that can follow the same observable trace. Observable-stable edges
    are epsilon transitions when stuttering is allowed. This finite powerset
    construction preserves hidden-state correlations that a merged projected
    edge graph would lose.
    """

    if not variables or len(variables) != len(set(variables)):
        raise ValueError("observable variables must be nonempty and unique")
    if max_product_states < 1:
        raise ValueError("max_product_states must be positive")
    # Share repeated values within this comparison, never across submissions.
    key = lru_cache(maxsize=4096)(value_key)
    source_projection = {
        state_id: _observable_tuple(state, variables, key)
        for state_id, state in source.states.items()
    }
    target_projection = {
        state_id: _observable_tuple(state, variables, key)
        for state_id, state in target.states.items()
    }
    source_outgoing: dict[str, list[RawEdge]] = {
        state_id: [] for state_id in source.states
    }
    target_outgoing: dict[str, list[RawEdge]] = {
        state_id: [] for state_id in target.states
    }
    for edge in source.edges:
        source_outgoing[edge.source].append(edge)
    for edge in target.edges:
        target_outgoing[edge.source].append(edge)
    for outgoing in (*source_outgoing.values(), *target_outgoing.values()):
        outgoing.sort(key=lambda item: (item.action, item.target))

    closure_cache: dict[str, frozenset[str]] = {}

    def epsilon_closure_one(start: str) -> frozenset[str]:
        if not allow_stuttering:
            return frozenset({start})
        cached = closure_cache.get(start)
        if cached is not None:
            return cached
        observable = target_projection[start]
        reached = {start}
        pending = deque([start])
        while pending:
            current = pending.popleft()
            for edge in target_outgoing[current]:
                if (
                    target_projection[edge.target] == observable
                    and edge.target not in reached
                ):
                    reached.add(edge.target)
                    pending.append(edge.target)
        result = frozenset(reached)
        closure_cache[start] = result
        return result

    def epsilon_closure(states: set[str] | frozenset[str]) -> frozenset[str]:
        if not allow_stuttering:
            return frozenset(states)
        closed: set[str] = set()
        for state in states:
            closed.update(epsilon_closure_one(state))
        return frozenset(closed)

    queue: deque[tuple[str, frozenset[str], int]] = deque()
    # For one source state, a smaller target set is the harder inclusion
    # obligation. If it succeeds, every target superset succeeds. If a target
    # superset fails, the subset fails too. Keep only the subset-minimal
    # obligations. This antichain preserves exact trace inclusion and avoids
    # an unnecessary powerset expansion.
    antichain: dict[str, set[frozenset[str]]] = {}
    active_product_states = 0
    added_product_states = 0
    explored_product_states = 0
    pruned_product_states = 0

    def add_product_state(
        source_state: str, target_states: frozenset[str], depth: int
    ) -> bool | None:
        """Add one non-dominated obligation.

        Return ``True`` when the state enters the queue, ``False`` when an
        existing subset dominates it, and ``None`` at the resource limit.
        """

        nonlocal active_product_states, added_product_states
        nonlocal pruned_product_states
        current = antichain.setdefault(source_state, set())
        if any(existing <= target_states for existing in current):
            pruned_product_states += 1
            return False
        dominated = {
            existing for existing in current if target_states < existing
        }
        next_active = active_product_states - len(dominated) + 1
        if (
            next_active > max_product_states
            or added_product_states >= max_product_states
        ):
            return None
        current.difference_update(dominated)
        current.add(target_states)
        active_product_states = next_active
        added_product_states += 1
        pruned_product_states += len(dominated)
        queue.append((source_state, target_states, depth))
        return True

    for source_initial in source.initial:
        observable = source_projection[source_initial]
        targets = epsilon_closure(
            {
                target_initial
                for target_initial in target.initial
                if target_projection[target_initial] == observable
            }
        )
        if not targets:
            return {
                "included": False,
                "complete": True,
                "mismatch_kind": "initial_state",
                "witness_depth": 0,
                "explored_product_states": added_product_states,
                "processed_product_states": explored_product_states,
                "active_product_states": active_product_states,
                "pruned_product_states": pruned_product_states,
            }
        added = add_product_state(source_initial, targets, 0)
        if added is None:
            return {
                "included": None,
                "complete": False,
                "resource_limit": "max_product_states",
                "max_product_states": max_product_states,
                "explored_product_states": added_product_states,
                "processed_product_states": explored_product_states,
                "active_product_states": active_product_states,
                "pruned_product_states": pruned_product_states,
                "explored_source_transitions": 0,
            }

    explored_transitions = 0
    maximum_depth = 0
    while queue:
        source_state, target_states, depth = queue.popleft()
        if target_states not in antichain[source_state]:
            continue
        explored_product_states += 1
        maximum_depth = max(maximum_depth, depth)
        for source_edge in source_outgoing[source_state]:
            explored_transitions += 1
            expected = source_projection[source_edge.target]
            source_is_epsilon = (
                allow_stuttering and expected == source_projection[source_state]
            )
            if source_is_epsilon:
                next_targets = set(target_states)
            else:
                next_targets = {
                    target_edge.target
                    for target_state in target_states
                    for target_edge in target_outgoing[target_state]
                    if target_projection[target_edge.target] == expected
                }
                next_targets = set(epsilon_closure(next_targets))
            if not next_targets:
                return {
                    "included": False,
                    "complete": True,
                    "mismatch_kind": "transition",
                    "witness_depth": depth + 1,
                    "source_action": source_edge.action,
                    "explored_product_states": added_product_states,
                    "processed_product_states": explored_product_states,
                    "active_product_states": active_product_states,
                    "pruned_product_states": pruned_product_states,
                    "explored_source_transitions": explored_transitions,
                }
            added = add_product_state(
                source_edge.target,
                frozenset(next_targets),
                depth + 1,
            )
            if added is None:
                return {
                    "included": None,
                    "complete": False,
                    "resource_limit": "max_product_states",
                    "max_product_states": max_product_states,
                    "explored_product_states": added_product_states,
                    "processed_product_states": explored_product_states,
                    "active_product_states": active_product_states,
                    "pruned_product_states": pruned_product_states,
                    "explored_source_transitions": explored_transitions,
                }

    return {
        "included": True,
        "complete": True,
        "mismatch_kind": None,
        "witness_depth": None,
        "explored_product_states": added_product_states,
        "processed_product_states": explored_product_states,
        "active_product_states": active_product_states,
        "pruned_product_states": pruned_product_states,
        "explored_source_transitions": explored_transitions,
        "maximum_product_depth": maximum_depth,
    }
