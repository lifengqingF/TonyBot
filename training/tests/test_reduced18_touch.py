import numpy as np
import pytest
from openhand_rl.semantic_candeur import Opening, plan, c6_trim


def test_current_shape_limits():
    series = np.array([c6_trim(ms*.001,"deep") for ms in range(-200,300)])
    assert min(series)==pytest.approx(-.075)
    assert max(series)==0
    assert max(abs(np.diff(series)))<.005
    assert np.all(series[:92]==0)
    assert np.all(series[154:]==0)


def test_no_prepermission_or_other_axis_change():
    def command(touch,idx,permission=True):
        spec = dict(start=1,policy="lead",count=32,touch=touch)
        ctrl = Opening(plan(spec),None,spec)
        t = int(round(1000*ctrl.task[idx].on))-66
        ctrl.visual.last = ctrl.visual.stamp = t
        ctrl.feedback[7540] = (7560,100,.2,112)
        if permission:
            ctrl.ready.add(idx)
        return ctrl.command(t)
    for idx in range(16):
        np.testing.assert_array_equal(command(None,idx,False),command("deep",idx,False))
        expected = np.zeros(18)
        if idx in (8,12):
            expected[6] = -.075
        np.testing.assert_allclose(command("deep",idx)-command(None,idx),expected,atol=1e-10)
