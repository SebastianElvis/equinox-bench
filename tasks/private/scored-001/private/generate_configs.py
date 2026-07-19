"""Generate repetitive TLC configs for scored-001."""

from pathlib import Path

HERE = Path(__file__).resolve().parent

SMALL = """CONSTANTS
  Proc = {p0, p1}
  Obj = {o0}
  None = none0
  MaxEra = 2
  MaxFast = 2
  MaxOps = 1
  MaxTag = 2
"""

MEDIUM = """CONSTANTS
  Proc = {a0, b0}
  Obj = {x0}
  None = nil0
  MaxEra = 3
  MaxFast = 2
  MaxOps = 1
  MaxTag = 2
"""

EDGE = """CONSTANTS
  Proc = {solo0}
  Obj = {item0}
  None = absent0
  MaxEra = 2
  MaxFast = 2
  MaxOps = 1
  MaxTag = 2
"""

PARENT = """CONSTANTS
  Proc = {p0, p1}
  Obj = {o0}
  None = none0
  MaxEra = 2
  MaxFast = 1
  MaxOps = 2
  MaxTag = 2
"""

FILES = {
    "success-small.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT HiddenSafety\n",
    "success-medium.cfg": MEDIUM + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT HiddenSafety\n",
    "success-edge.cfg": EDGE + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT HiddenSafety\n",
    "success-parent.cfg": PARENT + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT HiddenSafety\n",
    "reach-fast.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoFast\n",
    "reach-published.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoPublished\n",
    "reach-help.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoHelp\n",
    "reach-ready.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoReady\n",
    "reach-held-retired.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoHeldRetired\n",
    "reach-second-pass.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoSecondPass\n",
    "reach-reclaimed.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoReclaimed\n",
    "reach-parent-guard.cfg": PARENT + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoParentGuard\n",
    "reach-retired.cfg": SMALL + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nINVARIANT NoRetired\n",
    "liveness-fair.cfg": EDGE + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nPROPERTY HiddenLiveness\n",
    "liveness-candidate-spec.cfg": EDGE + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nPROPERTY HiddenCandidateProgress\n",
    "liveness-candidate-fairness.cfg": EDGE + "SPECIFICATION Spec\nCONSTRAINT StateConstraint\nPROPERTY HiddenRequiredFairness\n",
    "liveness-unfair.cfg": EDGE + "SPECIFICATION UnfairSpec\nCONSTRAINT StateConstraint\nPROPERTY HiddenLiveness\n",
    "liveness-no-protect.cfg": EDGE + "SPECIFICATION NoProtectFairSpec\nCONSTRAINT StateConstraint\nPROPERTY HiddenLiveness\n",
    "liveness-no-helper.cfg": SMALL + "SPECIFICATION NoHelperFairSpec\nCONSTRAINT StateConstraint\nPROPERTY HiddenLiveness\n",
    "liveness-no-scan.cfg": EDGE + "SPECIFICATION NoScanFairSpec\nCONSTRAINT StateConstraint\nPROPERTY HiddenLiveness\n",
}

for name, text in FILES.items():
    (HERE / name).write_text(text)
