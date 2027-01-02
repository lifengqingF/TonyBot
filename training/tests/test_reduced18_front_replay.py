from types import SimpleNamespace as NS
import numpy as np
import pytest
from openhand_rl import index_approach as index
from openhand_rl.descent_screen import conditions
from openhand_rl.front_replay import physical, Checkpoint


def test_only_runtime_ignored():
    r = {"config":{"semantic":dict(elapsed_s=1,provider_s=.8,age=40)},"events":[1]}
    a = physical(r)
    assert a=={"config":{"semantic":{"age":40}},"events":[1]}
    p = Checkpoint()
    p.first = p.hashes = [b"abc"]
    with pytest.raises(AssertionError):
        p.verify(r,dict(r,events=[]))


def test_held_preflight_is_factorial():
    def test(name,age=40):
        points = {"middle":[-30,43,74],"index":[-54,42,75],"little":[45,32,38]}
        d = NS(fan_shape=name,feedback={"survey":[(6000-age,6000,points)]})
        a = np.zeros(18)
        index.position(d,6.,a)
        return a
    base = test("rest17")
    assert np.flatnonzero(base).tolist()==[16]
    assert np.flatnonzero(test("fan4")-base).tolist()==[3]
    assert np.flatnonzero(test("turn8")-base).tolist()==[7,11]
    assert np.allclose(test("both48"),test("fan4")+test("turn8")-base)
    assert np.allclose(test("both48",46),base)
    assert np.flatnonzero(test("yaw12")-test("fan4")).tolist()==[11]
    assert np.flatnonzero(test("fold8")-test("fan4")).tolist()==[7]
    assert np.allclose(test("yaw12")+test("fold8")-test("fan4"),test("both48"))
    assert np.allclose(test("match48",46),base)
    assert np.flatnonzero(test("freeM7")).tolist()==[6]


def test_replay_not_in_fresh():
    cases = list(conditions("frontcheck"))
    assert len(cases)==4
    assert not {a[0] for a in cases} & {a[0] for a in conditions("prehold")}


def test_trace_catches_motor_divergence():
    import mujoco as mj
    m = mj.MjModel.from_xml_string("<mujoco><worldbody><body><joint/><geom size='.01'/></body></worldbody></mujoco>")
    d = mj.MjData(m)
    p = Checkpoint()
    p.model = m
    p.trace(p.step,d,np.zeros(18),None,None)
    p.restoring = True
    p.first,p.hashes = p.hashes,[]
    with pytest.raises(AssertionError,match="first divergence"):
        p.trace(p.step,d,np.ones(18)*.0001,None,None)


def test_second_permission_routes_to_named_digit():
    from openhand_rl.candeur_duet import plan
    from openhand_rl.candeur_voices import currents
    def current(name,ready):
        spec = dict(segment="hold13",pose="long",shape=name)
        driver = NS(spec=spec,task=plan(spec),fan_shape=name,ready=ready,
                    bias=np.zeros(2),feedback={})
        assert driver.task[1].name=="index"
        return currents(driver,6.63)
    assert np.array_equal(current("digit48",{0}),current("match48",{0}))
    delta = current("digit48",{0,1})-current("match48",{0,1})
    assert np.flatnonzero(delta).tolist()==[2,3]
    assert np.allclose(delta[[2,3]],[.108,.016])
