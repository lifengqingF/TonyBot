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
    assert np.flatnonzero(test("freeM7")).tolist()==[6]


def test_replay_not_in_fresh():
    cases = list(conditions("frontcheck"))
    assert len(cases)==4
    assert not {a[0] for a in cases} & {a[0] for a in conditions("prehold")}
