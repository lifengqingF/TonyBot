from types import SimpleNamespace as NS
import numpy as np
from openhand_rl.candeur_duet import plan
from openhand_rl.candeur_voices import currents
from openhand_rl.installation_signature import estimate
from openhand_rl.descent_screen import conditions


def request(name,t,age=40,v=.025,permit=True):
    spec = dict(segment="hold13",shape=name,pose="long")
    cue = [6620,6620+age,-24.,43.,35.,v]
    d = NS(fan_shape=name,task=plan(spec),feedback={"index_pickup":cue},spec=spec,
           bias=np.zeros(2),ready={0,1} if permit else {0})
    return currents(d,t)


def test_brake_is_m1_only_and_requires_admission():
    for name in ("soft48","coast48","easeIn48"):
        for t in (6.64,6.661,6.78,7.63):
            assert np.array_equal(request(name,t),request("digit48",t))
        assert np.array_equal(request(name,6.69,permit=False),request("digit48",6.69,permit=False))
        delta = request(name,6.695)-request("digit48",6.695)
        assert np.flatnonzero(delta).tolist()==[0] and -.051<delta[0]<0
        assert request(name,6.695,v=.06)[0]!=request(name,6.695,v=.02)[0]


def test_signature_exports_no_fixture():
    trace = dict(trip=None,rows=[[t,t+8,0.,0.,True] for t in range(6300,8001,4)],
                 current=[[t,.2,.2] for t in range(6300,8001,4)])
    result = estimate(trace)
    assert set(result)=={"delta_mm","noise_mm","residual_mm","margin_mm","predicted"}
    trace["rows"][0][1] += 1
    assert estimate(trace) is None
    assert estimate(dict(trace,trip=6900)) is None


def test_delay_pairs():
    assert list(conditions("optPlay"))==list(conditions("optProbe"))
    assert len(list(conditions("optPlay")))==2
    assert not set(conditions("impact")) & set(conditions("optPlay"))

def test_staged_support_keeps_pickup_and_only_modifies_authorized_index():
    for t in (6.66,6.69,6.72,6.73,6.91):
        assert np.array_equal(request("sustain48",t),request("soft48",t))
    diff = request("sustain48",6.79)-request("soft48",6.79)
    assert np.flatnonzero(diff).tolist()==[0] and np.isclose(diff[0],.015)
    assert np.array_equal(request("sustain48",6.79,permit=False),request("soft48",6.79,permit=False))


def test_split_profiles_have_separate_m1_windows():
    for t in (6.69,6.72,6.728):
        assert np.array_equal(request("continuous48",t),request("soft48",t))
    for name,t,low,high in (("gentle48",6.699,-.015,-.010),("continuous48",6.78,.024,.026)):
        delta = request(name,t)-request("soft48",t)
        assert np.flatnonzero(delta).tolist()==[0] and low<delta[0]<high
        assert np.array_equal(request(name,t,permit=False),request("soft48",t,permit=False))
    assert np.array_equal(request("gentle48",6.77),request("soft48",6.77))
