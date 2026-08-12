base = open('probe.cfg').read().split('SPECIFICATION')[0]
for p in ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']:
    open('probe_%s.cfg' % p, 'w').write(base + 'SPECIFICATION Spec\nINVARIANT %s\n' % p)
