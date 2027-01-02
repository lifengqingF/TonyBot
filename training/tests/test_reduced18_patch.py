import numpy as np
import pytest
from openhand_rl.candeur_reference import FRAME
from openhand_rl.semantic_views import Calibration,VIEWS
from openhand_rl.key_patch import Ramp,displacement


def setup():
    cals = []
    for name,x in zip(VIEWS,(-.1,0,.1)):
        cals.append(Calibration(name,320,160,150,(x,0,.32),((1,0,0),(0,-1,0),(0,0,-1))))
    dots = [[-.0285,.006,.036],[-.0185,.006,.036]]
    def projections(targets):
        return [c.project(v)[0].tolist() for c in cals for v in targets]
    return cals,projections(dots),projections(FRAME)


def test_patch_disparity_and_visibility():
    cals,dots,frame = setup()
    assert displacement(cals,100,140,dots,frame)==pytest.approx(4.)
    assert displacement(cals,100,146,dots,frame) is None
    assert displacement(cals,100,140,dots,[None]*24) is None
    dots[0] = None
    assert displacement(cals,100,140,dots,frame) is None


def test_loss_latched_and_rate_limited():
    cals,dots,frame = setup()
    probe = Ramp(cals)
    assert probe.current(6700,False)==-.05
    for ms in range(6600,7070):
        probe.current(ms,True)
    assert probe.amps==pytest.approx(.40)
    probe.pending.append((7070,(7050,[None]*6,frame),.40))
    probe.deliver(7070)
    assert probe.trip==7070
    probe.pending.append((7090,(7070,dots,frame),.40))
    probe.deliver(7090)
    samples = [probe.current(t,True) for t in range(7090,7400)]
    assert max(abs(np.diff(samples)))<.002001
    assert probe.trip==7070 and samples[-1]==pytest.approx(-.05)
