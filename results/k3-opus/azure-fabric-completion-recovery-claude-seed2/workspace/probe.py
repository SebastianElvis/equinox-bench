"""Offline cross-check of the Solution model: BFS over the state space with
the same transitions and invariants, reporting deadlocks and action coverage."""
from itertools import product

IDS = ("r1", "r2", "r3")
MAXINFLIGHT = 2
MAXOPS = 3


def init():
    z = lambda v: tuple(v for _ in IDS)
    return ("Connecting", z("Unused"), z("None"), z(0), z(False), z(False),
            0, z(0), 0, 0, frozenset())


def upd(t, i, v):
    l = list(t)
    l[i] = v
    return tuple(l)


def succ(s):
    """yield (action_name, next_state)"""
    V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8 = s
    out = []
    if V2 in ("Connecting", "Handshaking"):
        out.append(("A2", ("Handshaking" if V2 == "Connecting" else "Established",
                           V11, V7, V3, V9, V1, V5, V4, V6, V10, V8)))
    if V2 == "Established":
        out.append(("A1", ("TearingDown", V11, V7, V3, V9, V1, V5, V4, V6, V10, V8)))
    if V2 == "TearingDown" and not any(x == "Issued" for x in V11):
        out.append(("A8", ("Down", V11, V7, V3, V9, V1, V5, V4, V6, V10, V8)))
    if V2 == "Down":
        out.append(("A10", ("Connecting", V11, V7, V3, V9, V1, V5, V4, V6, V10, V8)))
    for n, i in enumerate(IDS):
        for k in ("Zc", "NonZc"):
            if V2 == "Established" and V11[n] == "Unused" and V5 < MAXINFLIGHT and V6 < MAXOPS:
                out.append(("A9", (V2, upd(V11, n, "Issued"), upd(V7, n, k), upd(V3, n, 0),
                                   upd(V9, n, False), upd(V1, n, True), V5 + 1, V4,
                                   V6 + 1, V10 + 1, V8)))
        if V11[n] == "Issued" and V7[n] == "Zc" and V3[n] == 0:
            out.append(("A4", (V2, V11, V7, upd(V3, n, 1), upd(V9, n, True), V1,
                               V5, V4, V6, V10, V8)))
        if V11[n] == "Issued" and V7[n] == "Zc" and V3[n] == 1:
            out.append(("A6", (V2, upd(V11, n, "Completed"), V7, upd(V3, n, 2), V9,
                               upd(V1, n, False), V5 - 1, V4, V6, V10 - 1, V8)))
        if V11[n] == "Issued" and V7[n] == "NonZc" and V3[n] == 0:
            out.append(("A3", (V2, upd(V11, n, "Completed"), V7, upd(V3, n, 1),
                               upd(V9, n, True), upd(V1, n, False), V5 - 1, V4, V6,
                               V10 - 1, V8)))
        if V2 == "TearingDown" and V11[n] == "Issued":
            if V7[n] == "Zc" and V3[n] >= 1:
                n8, n10 = V8 | {(i, V4[n])}, V10
            else:
                n8, n10 = V8, V10 - 1
            out.append(("A7", (V2, upd(V11, n, "Failed"), V7, V3, V9, upd(V1, n, False),
                               V5 - 1, V4, V6, n10, frozenset(n8))))
        if V11[n] in ("Completed", "Failed"):
            out.append(("A11", (V2, upd(V11, n, "Unused"), upd(V7, n, "None"),
                                upd(V3, n, 0), upd(V9, n, False), upd(V1, n, False),
                                V5, upd(V4, n, V4[n] + 1), V6, V10, V8)))
    for lc in V8:
        out.append(("A5", (V2, V11, V7, V3, V9, V1, V5, V4, V6, V10 - 1,
                           frozenset(V8 - {lc}))))
    return out


def invariants(s):
    V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8 = s
    bad = []
    # O15 domains
    if not (V2 in ("Connecting", "Handshaking", "Established", "TearingDown", "Down")
            and all(x in ("Unused", "Issued", "Completed", "Failed") for x in V11)
            and all(x in ("None", "Zc", "NonZc") for x in V7)
            and all(x in (0, 1, 2) for x in V3)
            and all(0 <= g <= MAXOPS for g in V4)
            and 0 <= V5 <= MAXINFLIGHT and 0 <= V6 <= MAXOPS and 0 <= V10 <= MAXOPS
            and all(lc[0] in IDS and 0 <= lc[1] <= MAXOPS for lc in V8)):
        bad.append("O15")
    live = [n for n, x in enumerate(V11) if x == "Issued"]
    if not (V5 == len(live) and V5 <= MAXINFLIGHT):
        bad.append("O1")
    if V10 != V5 + len(V8):
        bad.append("O10")
    for (i, g) in V8:
        n = IDS.index(i)
        if not (g <= V4[n] and (V11[n] != "Issued" or g < V4[n])
                and (g != V4[n] or V11[n] == "Failed")):
            bad.append("O6")
    for n in range(len(IDS)):
        if not (V9[n] == (V3[n] >= 1)
                and (V11[n] != "Completed" or V9[n])
                and not (V11[n] == "Failed" and V7[n] == "NonZc" and V9[n])
                and (V11[n] != "Unused" or (not V9[n] and V3[n] == 0))):
            bad.append("O4")
        if V1[n] != (V11[n] == "Issued"):
            bad.append("O11")
        if not ((V7[n] == "None") == (V11[n] == "Unused")
                and (V7[n] != "NonZc" or V3[n] <= 1)
                and (not (V11[n] == "Issued" and V7[n] == "Zc") or (V1[n] and V3[n] <= 1))
                and (not (V11[n] == "Completed" and V7[n] == "Zc") or V3[n] == 2)
                and (not (V11[n] == "Completed" and V7[n] == "NonZc") or V3[n] == 1)):
            bad.append("O8")
    return bad


seen = {init()}
stack = [init()]
cover = {}
deadlocks = []
violations = []
while stack:
    s = stack.pop()
    b = invariants(s)
    if b and len(violations) < 5:
        violations.append((sorted(set(b)), s))
    t = succ(s)
    if not t:
        deadlocks.append(s)
    for a, n in t:
        cover[a] = cover.get(a, 0) + 1
        if n not in seen:
            seen.add(n)
            stack.append(n)

print("states:", len(seen))
print("coverage:", dict(sorted(cover.items())))
print("deadlocks:", len(deadlocks), deadlocks[:2])
print("violations:", violations[:3])
