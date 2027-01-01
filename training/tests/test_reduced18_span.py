import numpy as np
import pytest
from openhand_rl.candeur_duet import plan
from openhand_rl import candeur_voices as v


def test_entry_profiles_share_clock_and_build():
    for name in v.PAIR:
        spec = dict(segment="entry13",shape=name,pose="long")
        first,second = plan(spec)
        assert (first.name,first.midi,first.on,first.hold)==("little",79,5.,3.6)
        assert (second.name,second.midi,second.on,second.hold)==("middle",75,5.9,.9)
        with pytest.raises(ValueError):
            plan(dict(spec,pose="high"))


def test_lower_voice_requires_permission():
    from types import SimpleNamespace
    spec = dict(segment="entry13",shape="clear2",pose="long")
    d = SimpleNamespace(spec=spec,fan_shape=spec["shape"],task=plan(spec),
                        bias=np.zeros(2),ready={0})
    assert v.currents(d,6.3)[2]==pytest.approx(-.05)
    d.ready.add(1)
    assert v.currents(d,6.3)[2]>.1
    assert v.currents(d,6.3)[6]>.1
    assert v.currents(d,7.2)[2]<0
    assert v.currents(d,7.2)[6]>.1


def test_complete_bar_clock():
    task = plan(dict(segment="bar13",shape="clear4",pose="long"))
    assert [c.midi for c in task]==[79,75,74,72,78,75,74,72]
    assert [c.on for c in task]==pytest.approx([5,5.9,6.8,7.7,8.6,9.5,10.4,11.3])
    assert [c.hold for c in task]==pytest.approx([3.6,.9,.9,.9]*2)


@pytest.mark.parametrize("y,allow",[(None,False),(.068,False),(.042,True)])
def test_d5_front_landing(y,allow):
    from types import SimpleNamespace as NS
    spec = dict(segment="bar13",shape="clear4",pose="long")
    driver = NS(spec=spec,task=plan(spec),feedback={},ready={0,1,2},
                fan_shape="clear4",permissions=[[2,74,6600,6580,-3]])
    points = {} if y is None else {"index":np.array([-.024,y,.08])}
    v.observe(driver,NS(views=[NS(capture_ms=6580)],receipt_ms=6600),points)
    assert (2 in driver.ready)==allow
    assert bool(driver.permissions)==allow
    assert {0,1}<=driver.ready
