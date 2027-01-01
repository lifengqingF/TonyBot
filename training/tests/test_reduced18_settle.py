"""Exercise real command deltas after the underlying score profile is selected."""
import numpy as np
import pytest
from openhand_rl.candeur_duet import Duet, plan


def profile(shape):
    spec = dict(policy="duet",shape=shape,segment="phrase")
    ctrl = Duet(plan(spec),None,spec)
    # Synthetic authorization for command isolation only.
    ctrl.ready.update(range(len(ctrl.task)))
    ctrl.reference.deadlines.clear()
    ctrl.visual.tick = lambda ms: None
    return ctrl


@pytest.mark.parametrize("shape,brake,pickup", [
    ("coast",.018,0),("catch",.018,.028),("float7",.035,.045)])
def test_requested_current(shape,brake,pickup):
    base,ctrl = profile("fine"),profile(shape)
    for i,offset,j,delta in ((8,-15,0,.88*pickup),(10,-75,6,-brake),(10,70,6,0)):
        stamp = round(ctrl.task[i].on*1000)+offset
        expected = np.zeros(18)
        expected[j] = delta
        np.testing.assert_allclose(ctrl.command(stamp)-base.command(stamp),expected,atol=1e-12)


def test_lost_authorization():
    base,ctrl = profile("fine"),profile("catch")
    for driver in (base,ctrl):
        driver.ready.remove(10)
    np.testing.assert_array_equal(ctrl.command(15675),base.command(15675))
    assert ctrl.visual.fault=="unready"


@pytest.mark.parametrize("i",[8,18])
def test_early_braking_confined_to_index(i):
    base,ctrl = profile("catch"),profile("soft2")
    for offset,delta in ((-150,0),(-97,-.026*.88),(-49,0)):
        stamp = round(ctrl.task[i].on*1000)+offset
        expected = np.zeros(18)
        expected[0] = delta
        np.testing.assert_allclose(ctrl.command(stamp)-base.command(stamp),expected,atol=1e-12)
