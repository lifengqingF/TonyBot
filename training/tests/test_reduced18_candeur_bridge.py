import numpy as np
import pytest
from openhand_rl.candeur_bridge import plan,Bridge,SWITCH_MS


def controller():
    spec = dict(shape="handoff",segment="bridge",policy="duet",start=1,centered=True)
    ctrl = Bridge(plan(spec),None,spec)
    ctrl.left.ready.update(range(122))
    ctrl.left.trim = .026
    ctrl.second.advance = .014
    ctrl.feedback.update({57600+t:(t+57640,0.,0.,0.) for t in (7540,9300,14720,43600)})
    return ctrl


def test_registration_and_pulses():
    c = controller()
    assert c.left.visual is c.right.visual
    assert len(c.task)==130
    assert c.task[121].bar==8 and c.task[122].bar==9
    assert c.task[122].on==pytest.approx(115.75)
    assert all(x.hold==.16 for x in c.task[:122])
    assert all(x.hold==.9 for x in c.task[122:])
    assert [x.midi for x in c.task[122:]]==[77,74,72,71]*2


def test_home_and_no_permission_carry():
    c = controller()
    samples = []
    for ms in (112650,114399,SWITCH_MS,115000):
        c.visual.last = c.visual.stamp = ms
        samples.append(c.command(ms))
    assert c.abort is None
    assert samples[0][11]==pytest.approx(.414)
    np.testing.assert_allclose(samples[1],samples[2],atol=1e-10)
    assert samples[3][11]>0
    assert 122 not in c.ready
    c.visual.last = c.visual.stamp = 115620
    c.command(115620)
    assert c.visual.fault=="unready"


def test_loss_cannot_restart_at_boundary():
    c = controller()
    c.visual.last = c.visual.stamp = 114300
    c.command(114350)
    c.command(SWITCH_MS)
    assert c.abort==pytest.approx(114.35)
    assert c.visual.fault=="stale"
    assert not c.right.ready
