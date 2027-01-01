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


def test_second_system_cues_and_registration():
    isolated = plan(dict(policy="lead",start=5,count=29))
    joined = plan(dict(policy="lead",start=1,count=61,centered=True))
    assert [c.midi for c in isolated] == (
        [79,77,76,74]*2+[77,76,74,72]*2+[71,69,72,71,74,72,71,69]+[67,71,72,74,67])
    assert [c.name for c in isolated[16:19]] == ["middle","index","ring"]
    assert isolated[-1].on==pytest.approx(.55+28*.9)
    for c,d in zip(isolated,joined[32:],strict=True):
        assert (c.midi,c.name)==(d.midi,d.name)
        assert d.on-c.on==pytest.approx(28.8)
        assert d.column-c.column==pytest.approx(25*26.95/23.5)
    with pytest.raises(ValueError):
        plan(dict(policy="lead",start=5,count=30))
