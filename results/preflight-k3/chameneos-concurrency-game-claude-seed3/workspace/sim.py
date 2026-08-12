import itertools

N = 4
M = 4
COL = ("blue", "red", "yellow")
FADED = "faded"
EMPTY = "empty"


def comp(a, b):
    if a == b:
        return a
    return [c for c in COL if c != a and c != b][0]


init = [(tuple((c, 0) for c in colors), EMPTY, 0)
        for colors in itertools.product(COL, repeat=M)]
seen = set(init)
stack = list(init)
bad = []
cases = set()
while stack:
    v1, v2, v3 = stack.pop()
    for cid in range(M):
        if v1[cid][0] == FADED:
            continue
        succ = []
        if v3 < N and v2 == EMPTY:
            succ.append((v1, cid, v3))
            cases.add("wait")
        if v2 != EMPTY and v2 != cid:
            o = v2
            nc = comp(v1[cid][0], v1[o][0])
            nv = list(v1)
            nv[cid] = (nc, v1[cid][1] + 1)
            nv[o] = (nc, v1[o][1] + 1)
            succ.append((tuple(nv), EMPTY, v3 + 1))
            cases.add("meet")
        if v3 == N and v2 == EMPTY:
            nv = list(v1)
            nv[cid] = (FADED, v1[cid][1])
            succ.append((tuple(nv), v2, v3))
            cases.add("fade")
        for t in succ:
            if t[2] == N and sum(x[1] for x in t[0]) != 2 * N:
                bad.append(t)
            if t not in seen:
                seen.add(t)
                stack.append(t)

print("states", len(seen), "violations", len(bad), "cases", cases)
print("fully faded", sum(1 for s in seen if all(x[0] == FADED for x in s[0])))
print("max V3", max(s[2] for s in seen))
