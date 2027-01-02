from types import SimpleNamespace as NS
import numpy as np
import pytest
from openhand_rl import index_approach as a, candeur_voices as voice
from openhand_rl.descent_screen import conditions
from openhand_rl.candeur_duet import plan


def sample(delay=40):
    return [(t,t+delay,{"index":[-24.-j,45.-j*.1,75.-j*.5]})
            for j,t in enumerate((6580,6600,6620))]


def test_only_finite_causal_motion():
    assert a.observe(sample(46)) is None
    assert a.observe(sample()[:2]) is None
    bad = sample()
    bad[0][2].clear()
    assert a.observe(bad) is None
    assert a.observe(sample(40))[2]<a.observe(sample(20))[2]
    assert a.observe(sample())[5]==pytest.approx(.025)


def test_each_age_against_same_hardware():
    assert len(list(conditions("dfresh")))==8
    assert not {r[0] for r in conditions("dfresh")} & {r[0] for r in conditions("dcross")}


def requests(shape,authorized=True,delay=40):
    spec = dict(segment="index13",shape=shape,pose="long")
    task = plan(spec)
    motion = a.observe(sample(delay))
    d = NS(spec=spec,fan_shape=shape,feedback={"index_motion":motion,"index_pickup":motion},
           bias=np.zeros(1),task=task,ready={0} if authorized else set())
    assert task[0].midi==74 and task[0].on==pytest.approx(6.8)
    return voice.currents(d,6.685)


def test_actual_current_boundary():
    ref = requests("d5q")
    changed = requests("loadD")
    assert set(np.flatnonzero(abs(changed-ref)>1e-10))=={0,1,16}
    assert changed[0]>ref[0] and changed[1]>ref[1] and changed[16]<ref[16]
    assert np.allclose(requests("loadD",False),requests("d5q",False))
    assert requests("loadD",delay=20)[0]!=pytest.approx(changed[0])
    assert np.max(np.abs(changed))<=.675


def test_late_trim_requires_received_speed():
    motion = a.observe(sample())
    def request(speed,t):
        d = NS(ready={0},fan_shape="firmD",
               feedback={"index_pickup":motion,"index_fall":[6660,6700,-23.,44.,31.,speed]})
        current = np.zeros(18)
        a.apply(d,t,current)
        return current
    assert np.allclose(request(.02,6.701),request(.08,6.701))
    assert request(.02,6.72)[0]>request(.08,6.72)[0]
    assert np.allclose(request(.02,6.78),request(.08,6.78))
