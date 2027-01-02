from types import SimpleNamespace as NS
import numpy as np
import pytest
from openhand_rl import candeur_voices as v
from openhand_rl.candeur_duet import plan


def test_error_sign_slew_and_stale_decay():
    d = NS(fan_shape="aimA",feedback={"survey":[
        (s,s+20,{"little":[40.,52.,69.]}) for s in (4740,4760,4780)]})
    a = np.zeros(18)
    v.align(d,4.8,a)
    assert a[7]==pytest.approx(.00045)
    assert np.count_nonzero(a)==1
    v.align(d,4.84,np.zeros(18))
    assert np.allclose(d.lateral,0.)


@pytest.mark.parametrize("segment",["hold13","index13"])
def test_written_d5_approach(segment):
    spec = dict(segment=segment,shape="landA",pose="long")
    task = plan(spec)
    assert task[-1].on==pytest.approx(6.8)
    assert task[-1].hold==pytest.approx(.9)
    assert task[-1].midi==74
    if segment=="hold13":
        assert task[0].on+task[0].hold==pytest.approx(8.6)


@pytest.mark.parametrize("z,allow",[(.061,False),(.071,True)])
def test_height_reserve(z,allow):
    spec = dict(segment="index13",shape="landA",pose="long")
    d = NS(spec=spec,task=plan(spec),feedback={},ready={0},fan_shape="landA",
           permissions=[[0,74,6600,6580,1]])
    v.observe(d,NS(receipt_ms=6600,views=[NS(capture_ms=6580)]),
              {"index":np.array([-.024,.044,z])})
    assert bool(d.ready)==allow


def test_unload_preserves_last_command_at_trip():
    d = NS(abort=None,last=np.full(18,.1))
    assert np.allclose(v.unload(d,6.66),d.last)
    late = v.unload(d,6.96)
    assert late[6]==pytest.approx(-.05)
    assert late[7]==pytest.approx(.1)
    assert d.abort==6.66


def test_rail_endpoint_beyond_front_corner():
    from openhand_rl.candeur_install import tip_gap
    lo,hi = (0,0,0),(10,10,10)
    assert tip_gap((5,-3,14),lo,hi,6)==pytest.approx((-1,20**.5-3))
    assert tip_gap((5,13,14),lo,hi,6)==pytest.approx((-1,13+20**.5))
    assert tip_gap((5,5,5),lo,hi,6)==(-11,11)
    assert tip_gap((19,5,5),lo,hi,6)==(3,0)


def test_rise_only_changes_little_pickup_before_hold():
    def command(shape):
        spec = dict(segment="entry13",shape=shape,pose="long")
        d = NS(spec=spec,fan_shape=shape,feedback={},task=plan(spec),
               bias=np.zeros(2),ready={0})
        return v.currents(d,4.88)
    old = command("glideH")
    new = command("riseB")
    assert new[6]!=pytest.approx(old[6])
    assert np.allclose(np.delete(old,6),np.delete(new,6))


def test_lead_keeps_score_clock_and_requires_permission():
    for shape in v.LEAD_G:
        spec = dict(segment="entry13",shape=shape,pose="long")
        d = NS(spec=spec,fan_shape=shape,feedback={},task=plan(spec),
               bias=np.zeros(2),ready=set())
        assert d.task[0].on==5.
        assert v.currents(d,4.87)[6]==pytest.approx(-.05)
        d.ready.add(0)
        assert v.currents(d,4.87)[6]>-.05
        assert v.currents(d,8.65)[6]==pytest.approx(-.05)
