import numpy as np
import pytest
from types import SimpleNamespace as NS
from openhand_rl import candeur_descent as descent, candeur_voices as v
from openhand_rl.candeur_duet import plan
from openhand_rl.descent_screen import conditions


def samples(bias=0.,outlier=0.):
    return [(t,t+40,{"little":[44.,50.,bias+h]})
            for t,h in zip(range(4780,4900,20),(71.,71.,71.,71.,71.+outlier,69.8))]


def test_robust_velocity_is_differential():
    a,b = [descent.robust(samples(offset,1.5),5000) for offset in (-.35,.35)]
    assert a[3]==pytest.approx(.06)
    assert a[3]==pytest.approx(b[3])
    assert a[4]+.70==pytest.approx(b[4])
    assert descent.robust(samples()[:-1],5000) is None
    old = samples()
    old[-1]=(4880,4926,old[-1][2])
    assert descent.robust(old,5000) is None
    old[2][2].clear()
    assert descent.robust(old,5000) is None


def test_independent_age_cross():
    for batch in ("cal","new"):
        fixed = [(s,b,d) for s,b,d,z,drop in conditions(batch)
                 if not z and not drop and d!="jitter"]
        assert len(fixed)==8
        assert len({(s,b) for s,b,d in fixed})==4
        assert all((s,b,"20") in fixed and (s,b,"40") in fixed for s,b,d in fixed)


def test_lower_trim_only_changes_authorized_middle_motor():
    def command(shape,t,allow):
        spec = dict(segment="entry13",shape=shape,pose="long")
        d = NS(spec=spec,task=plan(spec),bias=np.zeros(2),fan_shape=shape,
               ready={0,1} if allow else {0},feedback={"descent":descent.robust(samples(),5000)})
        return v.currents(d,t)
    for t in (4.98,5.83,6.74,7.1):
        a,b = [command(k,t,True) for k in ("medianG","pairedG")]
        assert np.allclose(np.delete(a,2),np.delete(b,2))
        assert np.isclose(a[2],b[2])==(t in (4.98,7.1))
        assert np.allclose(command("medianG",t,False),command("pairedG",t,False))
