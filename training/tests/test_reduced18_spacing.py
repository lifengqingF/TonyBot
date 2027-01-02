from types import SimpleNamespace as NS
import numpy as np
import pytest
from openhand_rl import index_approach as approach
from openhand_rl.descent_screen import conditions
from openhand_rl.candeur_duet import plan


def frames(delay):
    return [(s,s+delay,dict(index=[-24,44,74],middle=[-4-i,44,74]))
            for i,s in enumerate((6400,6420,6440))]


def test_closing_markers_and_age():
    assert approach.distance(frames(40))[1]<approach.distance(frames(20))[1]
    assert approach.distance(frames(46)) is None
    hist = frames(20)
    hist[1][2].pop("middle")
    assert approach.distance(hist) is None
    hist[1][2]["middle"] = [0,0,np.nan]
    assert approach.distance(hist) is None


def test_preflight_spread_only():
    d = NS(ready=set(),fan_shape="earlyD",feedback={"spacing":approach.distance(frames(40))})
    a = np.zeros(18)
    approach.apply(d,6.49,a)
    assert np.flatnonzero(a).tolist()==[3]
    assert a[3]==pytest.approx(.00027)
    a.fill(0)
    approach.apply(d,6.52,a)
    assert not a.any()


def test_held_little_does_not_authorize_index():
    spec = dict(segment="hold13",pose="long",shape="softD")
    task = plan(spec)
    assert [c.midi for c in task]==[79,74]
    assert [c.hold for c in task]==pytest.approx([3.6,.9])
    d = NS(spec=spec,ready={0},fan_shape="softD",feedback={"index_pickup":[6620,6660,-24,44,33,0]})
    a = np.zeros(18)
    approach.apply(d,6.69,a)
    assert not a.any()
    d.ready.add(1)
    approach.apply(d,6.69,a)
    assert a[0]>0 and a[16]<0


def test_separate_seeds():
    assert set(conditions("prehold"))==set(conditions("pre"))
    assert len(list(conditions("preval")))==8
    assert not set(conditions("preval")) & set(conditions("dfresh"))
