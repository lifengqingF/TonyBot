from types import SimpleNamespace as NS
import numpy as np
import pytest
from openhand_rl import candeur_voices as v, candeur_descent as descent
from openhand_rl.candeur_duet import plan


def survey(age,prev=71.4):
    return [(4860,4860+age,{"little":[45.,50.,prev]}),
            (4880,4880+age,{"little":[45.,50.,70.]})]


def test_prediction_uses_age_and_rejects_bad_data():
    a,b = [descent.estimate(survey(age),5000) for age in (20,40)]
    assert a[4]>b[4] and a[5]<b[5] and a[3]==pytest.approx(.07)
    assert descent.estimate(survey(46),5000) is None
    assert descent.estimate(survey(20,np.nan),5000) is None
    assert descent.estimate(survey(20),5020) is None
    lost = survey(20)
    lost[0][2].clear()
    assert descent.estimate(lost,5000) is None


def command(shape,t,cue,ready=True):
    spec = dict(segment="entry13",shape=shape,pose="long")
    d = NS(spec=spec,fan_shape=shape,feedback={"descent":cue},task=plan(spec),
           bias=np.zeros(2),ready={0} if ready else set())
    return v.currents(d,t)


@pytest.mark.parametrize("shape",descent.PROFILES)
def test_only_authorized_m7_changes(shape):
    cue = descent.estimate(survey(40),5000)
    for t in (4.91,4.95,4.99,5.12,8.6):
        a = command(shape,t,cue)
        b = command("riseB",t,None)
        assert np.allclose(np.delete(a,6),np.delete(b,6))
        assert command(shape,t,cue,False)[6]==pytest.approx(-.05)
        assert np.allclose(command(shape,t,None),b)
        if t<4.922 or t>=5.1:
            assert np.allclose(a,b)
        else:
            assert abs(a[6]-b[6])>.001
        assert abs(a[6])<=.675
    slower = descent.estimate(survey(40,70.8),5000)
    diff = command(shape,4.99,slower)[6]-command(shape,4.99,cue)[6]
    assert diff>0 if shape in ("phaseG","medianG","pairedG") else diff<0
