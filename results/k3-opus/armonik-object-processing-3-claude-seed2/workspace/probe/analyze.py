import re

txt = open('states.txt').read()
blocks = re.split(r'\nState \d+:\n', txt)
states = []
for b in blocks:
    m1 = re.search(r'V1 = (\{[^}]*\})', b)
    m2 = re.search(r'V2 = (\[[^\]]*\])', b)
    m3 = re.search(r'V3 = (\{[^}]*\})', b)
    if not (m1 and m2 and m3):
        continue
    dele = set(x.strip() for x in m1.group(1)[1:-1].split(',') if x.strip())
    tg = set(x.strip() for x in m3.group(1)[1:-1].split(',') if x.strip())
    st = dict(re.findall(r'(\w+) \|-> "(\w+)"', m2.group(1)))
    states.append((st, tg, dele))

print("states parsed:", len(states))


def count(f):
    return sum(1 for s in states if f(*s))


checks = [
    ("purged exists", lambda st, tg, d: any(v == 'purged' for v in st.values())),
    ("purged+deleted", lambda st, tg, d: any(st[o] == 'purged' and o in d for o in st)),
    ("purged+targeted", lambda st, tg, d: any(st[o] == 'purged' and o in tg for o in st)),
    ("completed+targeted", lambda st, tg, d: any(st[o] == 'completed' and o in tg for o in st)),
    ("registered+deleted", lambda st, tg, d: any(st[o] == 'registered' and o in d for o in st)),
    ("aborted+deleted", lambda st, tg, d: any(st[o] == 'aborted' and o in d for o in st)),
    ("all three deleted", lambda st, tg, d: len(d) == 3),
    ("BAD completed+deleted", lambda st, tg, d: any(st[o] == 'completed' and o in d for o in st)),
    ("BAD unknown+deleted", lambda st, tg, d: any(st[o] == 'unknown' and o in d for o in st)),
    ("BAD unknown+targeted", lambda st, tg, d: any(st[o] == 'unknown' and o in tg for o in st)),
    ("BAD registered+targeted+deleted", lambda st, tg, d: any(st[o] == 'registered' and o in tg and o in d for o in st)),
    ("three distinct lifecycle states", lambda st, tg, d: len(set(st.values())) == 3),
    ("targeted nonempty", lambda st, tg, d: len(tg) > 0),
]
for name, f in checks:
    print(name + ":", count(f))
