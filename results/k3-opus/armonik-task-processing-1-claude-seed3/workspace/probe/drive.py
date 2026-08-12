import subprocess, pathlib

HDR = "CONSTANTS\n    Task = {t, u, v}\n    IsDenumerableSet <- IsFiniteSet\n"

cases = [
    # (name, spec, property, expectation)
    ("NoRegister", "Spec", "NoRegister", "violated"),
    ("NoStage", "Spec", "NoStage", "violated"),
    ("NoDiscardR", "Spec", "NoDiscardR", "violated"),
    ("NoDiscardS", "Spec", "NoDiscardS", "violated"),
    ("NoAssign", "Spec", "NoAssign", "violated"),
    ("NoRelease", "Spec", "NoRelease", "violated"),
    ("NoProcess", "Spec", "NoProcess", "violated"),
    ("NoFinalize", "Spec", "NoFinalize", "violated"),
    ("NoMulti", "Spec", "NoMulti", "violated"),
    ("WeakO5", "WeakSpec", "O5", "violated"),
    ("WeakO7", "WeakSpec", "O7", "violated"),
    ("BareO6", "BareSpec", "O6", "violated"),
    ("BareO13", "BareSpec", "O13", "ok"),
]

for name, spec, prop, expect in cases:
    cfg = pathlib.Path("probe_%s.cfg" % name)
    cfg.write_text(HDR + "SPECIFICATION %s\nPROPERTY %s\n" % (spec, prop))
    out = subprocess.run(
        ["../tools/run-tlc", "-cleanup", "-workers", "4", "-config", str(cfg), "Probe"],
        capture_output=True, text=True).stdout
    if "No error has been found" in out:
        got = "ok"
    elif "violated" in out or "Error:" in out:
        got = "violated"
    else:
        got = "???\n" + out[-500:]
    print("%-12s %-10s %-10s expected=%-9s got=%s" % (name, spec, prop, expect, got))
    cfg.unlink()
