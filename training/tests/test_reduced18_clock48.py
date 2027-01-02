from types import SimpleNamespace as NS
import numpy as np
from openhand_rl.candeur_voices import currents
from openhand_rl.candeur_duet import plan
from openhand_rl.descent_screen import conditions


def amps(name,t,v=.06,age=40):
    spec = dict(segment="hold13",pose="long",shape=name)
    cue = [4880,4880+age,29.,v,14.,4.,0.]
    driver = NS(spec=spec,task=plan(spec),fan_shape=name,ready={0,1},
                bias=np.zeros(2),feedback={"descent":cue})
    return currents(driver,t)


def test_two_independent_timing_channels():
    for t,axis in [(4.943,6),(7.64,0)]:
        base = amps("digit48",t)
        delta = amps("clock48",t)-base
        assert np.flatnonzero(delta).tolist()==[axis]
        assert delta[6]>0 if axis==6 else delta[0]<0
        assert np.allclose(base+amps("clock48",t),amps("pick48",t)+amps("off48",t))
    for t in (4.921,5.,5.25,6.70,6.85,7.75,8.60):
        assert np.array_equal(amps("digit48",t),amps("clock48",t))
    assert amps("clock48",4.943,.04)[6]!=amps("clock48",4.943,.08)[6]


def test_new_mechanics_and_independent_delays():
    cases = set(conditions("frontnew"))
    assert len(cases)==8
    assert not {j[0] for j in cases} & {j[0] for j in conditions("frontcheck")}
    assert all((s,b,"40",z,d) in cases for s,b,_,z,d in cases)
