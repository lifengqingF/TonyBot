import numpy as np
import pytest
from openhand_rl.semantic_candeur import Approach, Opening, plan


def sample(z):
    return {"middle": (0.,0.,z*.001)}


@pytest.mark.parametrize("z0,z1,delay,expected", [
    (45,42,20,.014), (45,42,45,.014), (49,42,40,0.), (40,38,20,0.),
    (45,42,46,None), (45,42,-1,None), (45,float("nan"),20,None)])
def test_visible_motion_and_age(z0,z1,delay,expected):
    detector = Approach()
    detector.observe(sample(z0),43740,43740+delay)
    detector.observe(sample(z1),43760,43760+delay)
    assert detector.advance == expected


def test_phase_warp_keeps_release():
    detector = Approach()
    detector.advance = .014
    for thumb,limit in ((False,.014),(True,.018)):
        times = np.arange(-200,201)*.001
        warped = np.array([detector.phase(t,thumb) for t in times])
        assert max(warped-times)==pytest.approx(limit)
        assert min(np.diff(warped))>0
        np.testing.assert_array_equal(warped[times>=.04],times[times>=.04])


def full():
    spec = dict(start=1,count=122,repeat=True,adaptive=True,centered=True,
                policy="lead",touch="paired",setback_mm=7)
    ctrl = Opening(plan(spec),None,spec)
    ctrl.feedback = {t:(t+20,0.,0.,0.) for t in (7540,9300,14720,43600)}
    ctrl.approach.advance = .014
    return ctrl


def command(ctrl,t):
    ctrl.visual.last = ctrl.visual.stamp = t
    return ctrl.command(t)


def test_absolute_permissions_and_continuity():
    ctrl = full()
    for a,b in zip(ctrl.task[:61],ctrl.task[61:],strict=True):
        assert (a.name,a.column,a.midi)==(b.name,b.column,b.midi)
        assert b.on-a.on==pytest.approx(57.6)
    assert ctrl.task[61].on-ctrl.task[60].on==pytest.approx(3.6)
    ctrl.ready.update(range(61))
    ctrl.trim = .026
    np.testing.assert_allclose(command(ctrl,57599),command(ctrl,57600),atol=1e-12)
    np.testing.assert_allclose(command(ctrl,58150),command(ctrl,57600),atol=1e-12)
    assert not ctrl.visual.fault
    command(ctrl,57600+7586)
    assert ctrl.visual.fault=="missing_trajectory"


def test_missing_second_motion_latches_even_with_first():
    ctrl = full()
    ctrl.feedback.update({57600+t:v for t,v in ctrl.feedback.items()})
    command(ctrl,57600+43805)
    assert not ctrl.visual.fault
    command(ctrl,57600+43806)
    assert ctrl.visual.fault=="missing_approach"
    assert ctrl.abort==pytest.approx(101.406)
    assert not ctrl.ready


def test_no_first_pass_landing_reuse():
    ctrl = full()
    pads = {n:(0.,0.,0.) for n in ("index","ring","little")}
    ctrl.estimate_landing(pads,43560,43580)
    ctrl.estimate_landing(pads,57600+43600,57600+43620)
    assert 57600+43600 not in ctrl.feedback
