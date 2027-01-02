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


def test_shift_actual_plateau_not_authority():
    from openhand_rl import candeur_voices as voice
    spec = dict(segment="index13",shape="phaseD",pose="long")
    def pulse(speed,t):
        d = NS(spec=spec,task=plan(spec),fan_shape="phaseD",ready={0},bias=np.zeros(1),
               feedback={"index_fall":[6640,6680,-23,45,33,speed]})
        return voice.currents(d,t)
    assert pulse(.0,6.75)[0] > pulse(.12,6.75)[0]
    assert np.allclose(pulse(.0,6.8),pulse(.12,6.8))
    assert np.allclose(pulse(.0,6.67),pulse(.12,6.67))


def test_carry_has_bounded_current_slew():
    d = NS(feedback={"index_motion":[6260,6300,-46,44,35,0]})
    a = np.zeros(18)
    approach.carry(d,6.31,a)
    assert np.flatnonzero(a).tolist()==[1,16]
    assert a[1]==pytest.approx(.00015)
    assert a[16]==pytest.approx(.10)


def test_exit_is_only_a_release_change():
    from openhand_rl import candeur_voices as voice
    def pulse(name,t):
        spec = dict(segment="index13",shape=name,pose="long")
        d = NS(spec=spec,task=plan(spec),fan_shape=name,ready={0},bias=np.zeros(1),feedback={})
        return voice.currents(d,t)
    assert np.array_equal(pulse("exitD",6.74),pulse("rollD",6.74))
    diff = pulse("exitD",7.64)-pulse("rollD",7.64)
    assert np.flatnonzero(diff).tolist()==[0] and diff[0]<0
    assert not set(conditions("preexit")) & set(conditions("preval"))
