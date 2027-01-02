import numpy as np
import pytest
from openhand_rl.reverse_screen import Reversal
from openhand_rl.reverse_audit import features
from openhand_rl.outlet_audit import compare
from openhand_rl.exit_bridge import K, STRAIN


def test_no_pose_actuation_and_fault_latch():
    r = Reversal(5,True)
    a = np.arange(18,dtype=float)*.001
    a[0] = -.05
    out = np.array([r.command(t,a,t==1901) for t in range(1250,2600)])
    assert np.isclose(out[:,0].max(),.068)
    assert np.max(abs(np.diff(out[:,0])))<=.001001
    assert np.all(out[:,1:]==a[1:]) and out[-1,0]==-.05


def test_no_invented_crossing_and_capture_clock():
    rows = [[s,s+3,s%16384,0,0,s*1000,True] for s in range(1300,3599)]
    frames = [[s,s+40,dict(index=[0,0,60.-2*(s>=1700)],middle=[0,0,60.])]
              for s in range(1500,2000,20)]
    assert features(rows,frames[:11],1600,1) is None
    result = features(rows,frames,1600,1)
    assert result["first_ms"]==1700 and result["confirmed_ms"]==1760
    assert np.isclose(result["delta_mm"],440*2*np.pi/16384)


@pytest.mark.parametrize("j",[0,1])
@pytest.mark.parametrize("mode",["lost","late","full"])
def test_two_seat_faults(j,mode):
    feeds = [[[t,t+age,250] for t in range(6400,7901)] for age in (2,3)]
    active,stop = compare(*feeds,True,(j,mode))
    assert active[6728] and stop==6729 and not active[7899]


def test_axial_beam_scale():
    assert 29.56/K<25e-6 and 29.56*STRAIN<.001
