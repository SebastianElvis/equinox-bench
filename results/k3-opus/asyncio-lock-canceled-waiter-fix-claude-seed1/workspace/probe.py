import re

txt = open('submission/states.txt.dump').read()
blocks = [b for b in txt.split('\n\n') if 'V1 =' in b]
print("states:", len(blocks))


def parse(b):
    v1 = re.search(r'/\\ V1 = (\w+)', b).group(1)
    v3 = re.search(r'/\\ V3 = (.*)', b).group(1).strip()
    v2 = dict(re.findall(r'(Task\d) :> (\w+)', b))
    return v1, v3, v2


ps = [parse(b) for b in blocks]
seq = lambda v3: re.findall(r'Task\d', v3)

key = [p for p in ps if seq(p[1]) and all(p[2][t] == 'canceled' for t in seq(p[1]))
       and p[0] == 'unlocked' and 'running' in p[2].values()]
print("fixed-acquire-enabled (stale-only waiters, unlocked, a running task):", len(key))
for p in key[:5]:
    print("  ", p)

acq = [p for p in ps if 'acquired' in p[2].values() and seq(p[1])
       and all(p[2][t] == 'canceled' for t in seq(p[1]))]
print("acquired while stale entries remain:", len(acq))
for p in acq[:4]:
    print("  ", p)

print("states with canceled:", sum(1 for p in ps if 'canceled' in p[2].values()))
print("states with wakeup:", sum(1 for p in ps if 'wakeup' in p[2].values()))
print("max |V3|:", max(len(seq(p[1])) for p in ps))
print("terminal-ish (all done/canceled):",
      sum(1 for p in ps if all(v in ('done', 'canceled') for v in p[2].values())))
