from __future__ import annotations

from collections import deque
from typing import Any

from .projected_trace_basis import RawEdge, RawGraph


def _observable_tuple(
    state: dict[str, str], variables: list[str]
) -> tuple[str, ...]:
    missing = [name for name in variables if name not in state]
    if missing:
        raise ValueError(
            "TLC state omits observable variables: " + ", ".join(missing)
        )
    return tuple(state[name] for name in variables)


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
    source_projection = {
        state_id: _observable_tuple(state, variables)
        for state_id, state in source.states.items()
    }
    target_projection = {
        state_id: _observable_tuple(state, variables)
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
    seen: set[tuple[str, frozenset[str]]] = set()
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
                "explored_product_states": len(seen),
            }
        pair = (source_initial, targets)
        if pair not in seen:
            seen.add(pair)
            queue.append((source_initial, targets, 0))

    explored_transitions = 0
    maximum_depth = 0
    while queue:
        source_state, target_states, depth = queue.popleft()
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
                    "explored_product_states": len(seen),
                    "explored_source_transitions": explored_transitions,
                }
            pair = (source_edge.target, frozenset(next_targets))
            if pair not in seen:
                if len(seen) >= max_product_states:
                    return {
                        "included": None,
                        "complete": False,
                        "resource_limit": "max_product_states",
                        "max_product_states": max_product_states,
                        "explored_product_states": len(seen),
                        "explored_source_transitions": explored_transitions,
                    }
                seen.add(pair)
                queue.append((pair[0], pair[1], depth + 1))

    return {
        "included": True,
        "complete": True,
        "mismatch_kind": None,
        "witness_depth": None,
        "explored_product_states": len(seen),
        "explored_source_transitions": explored_transitions,
        "maximum_product_depth": maximum_depth,
    }
