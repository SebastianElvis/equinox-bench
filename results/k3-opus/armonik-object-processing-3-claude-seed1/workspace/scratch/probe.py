"""Independent brute-force check of the level-3 lifecycle model (3 objects).

Mirrors submission/Solution.tla so that invariants, permanence and the safety
part of the level-2 refinement can be validated without TLC.
"""
from itertools import chain, combinations

OBJ = ("o", "p", "q")
UNK, REG, COM, ABO, PUR = "unknown", "registered", "completed", "aborted", "purged"
STATES = (UNK, REG, COM, ABO, PUR)


def subsets(s):
    s = tuple(s)
    return chain.from_iterable(combinations(s, r) for r in range(len(s) + 1))


def nonempty_subsets(s):
    return [frozenset(x) for x in subsets(s) if x]


ALL_NONEMPTY = nonempty_subsets(OBJ)


def register(st, O):
    v2, v3, v1 = st
    if all(v2[o] == UNK for o in O):
        return (tuple(REG if o in O else v2[i] for i, o in enumerate(OBJ)), v3, v1)


def target(st, O):
    v2, v3, v1 = st
    if all(o not in v1 and v2[OBJ.index(o)] in (REG, COM, ABO) for o in O):
        return (v2, v3 | O, v1)


def untarget(st, O):
    v2, v3, v1 = st
    if O <= v3 and all(o not in v1 for o in O):
        return (v2, v3 - O, v1)


def outcome(target_state):
    def act(st, O):
        v2, v3, v1 = st
        if all(o not in v1 and v2[OBJ.index(o)] == REG for o in O):
            return (tuple(target_state if o in O else v2[i]
                          for i, o in enumerate(OBJ)), v3, v1)
    return act


complete = outcome(COM)
abort = outcome(ABO)


def purge(st, O):
    v2, v3, v1 = st
    if all(v2[OBJ.index(o)] == COM for o in O):
        return (tuple(PUR if o in O else v2[i] for i, o in enumerate(OBJ)), v3, v1)


def delete(st, O):
    v2, v3, v1 = st
    for o in O:
        s = v2[OBJ.index(o)]
        if s not in (REG, ABO, PUR):
            return None
        if s == REG and o in v3:
            return None
    return (v2, v3, v1 | O)


PARAM_ACTIONS = {"A5": register, "A6": target, "A8": untarget,
                 "A2": complete, "A1": abort, "A4": purge, "A3": delete}


def terminating(st):
    v2, v3, _ = st
    if all(v2[OBJ.index(o)] in (COM, ABO, PUR) for o in v3):
        return st


INIT = (tuple(UNK for _ in OBJ), frozenset(), frozenset())


def successors(st):
    out = []
    for name, act in PARAM_ACTIONS.items():
        for O in ALL_NONEMPTY:
            nxt = act(st, O)
            if nxt is not None:
                out.append((name, O, nxt))
    if terminating(st) is not None:
        out.append(("A7", None, st))
    return out


def project(v2):
    return tuple(COM if s == PUR else s for s in v2)


# ---- level 2 next-state relation on the projected variables ----
def l2_step(p, v3, p2, v32):
    if p == p2 and v3 == v32:
        return True
    for O in ALL_NONEMPTY:
        if (all(p[OBJ.index(o)] == UNK for o in O)
                and p2 == tuple(REG if o in O else p[i] for i, o in enumerate(OBJ))
                and v32 == v3):
            return True
        if (all(p[OBJ.index(o)] in (REG, COM, ABO) for o in O)
                and p2 == p and v32 == v3 | O):
            return True
        if O <= v3 and p2 == p and v32 == v3 - O:
            return True
        for tgt in (COM, ABO):
            if (all(p[OBJ.index(o)] == REG for o in O)
                    and p2 == tuple(tgt if o in O else p[i] for i, o in enumerate(OBJ))
                    and v32 == v3):
                return True
    return False


def main():
    seen = {INIT}
    stack = [INIT]
    covered = {name: 0 for name in list(PARAM_ACTIONS) + ["A7"]}
    edges = 0
    while stack:
        st = stack.pop()
        v2, v3, v1 = st
        # invariants
        assert all(s in STATES for s in v2), st
        assert all(v2[OBJ.index(o)] != UNK for o in v1), ("O5", st)
        assert all(not (v2[OBJ.index(o)] == REG and o in v3) or o not in v1
                   for o in OBJ), ("O22", st)
        assert all(v2[OBJ.index(o)] in (REG, ABO, PUR) for o in v1), ("O3", st)
        succ = successors(st)
        assert succ, ("deadlock", st)
        for name, O, nxt in succ:
            covered[name] += 1
            edges += 1
            n2, n3, n1 = nxt
            # permanence
            for i, o in enumerate(OBJ):
                if v2[i] == ABO:
                    assert n2[i] == ABO, ("O17", st, nxt)
                if v2[i] == PUR:
                    assert n2[i] == PUR, ("O18", st, nxt)
            # deleted objects are frozen
            for o in v1:
                i = OBJ.index(o)
                assert n2[i] == v2[i], ("O4 state", name, st, nxt)
                assert (o in n3) == (o in v3), ("O4 target", name, st, nxt)
            # no completed object is deleted without a purge first
            assert all(v2[OBJ.index(o)] != COM for o in n1), ("delete completed", st)
            # refinement safety
            assert l2_step(project(v2), v3, project(n2), n3), ("O20", name, st, nxt)
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    print("reachable states:", len(seen), "edges:", edges)
    print("action coverage:", covered)
    # positive reachability probes
    probes = {
        "purged": lambda s: PUR in s[0],
        "purged+deleted": lambda s: any(s[0][OBJ.index(o)] == PUR for o in s[2]),
        "registered deleted": lambda s: any(s[0][OBJ.index(o)] == REG for o in s[2]),
        "aborted deleted": lambda s: any(s[0][OBJ.index(o)] == ABO for o in s[2]),
        "targeted+purged": lambda s: any(s[0][OBJ.index(o)] == PUR for o in s[1]),
        "all three deleted": lambda s: len(s[2]) == 3,
        "targeted registered": lambda s: any(s[0][OBJ.index(o)] == REG for o in s[1]),
    }
    for label, pred in probes.items():
        print("reachable %-20s %s" % (label, any(pred(s) for s in seen)))


main()
