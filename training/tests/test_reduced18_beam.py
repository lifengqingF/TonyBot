from types import SimpleNamespace as NS
import numpy as np
import pytest
from openhand_rl.fairlead import install, measure, K, ROOT2
from openhand_rl.line_guard import Monitor
from openhand_rl.beam_audit import playback


def test_guide_elastic_energy_and_preload():
    m = NS(tendon=lambda name:NS(id=0),tendon_stiffness=np.array([3000.]),
           tendon_lengthspring=np.array([[-1.5,-.0015]]))
    x = install(m)
    assert np.isclose(-m.tendon_stiffness[0]*m.tendon_lengthspring[0,1],4.5)
    assert np.isclose(1/x["series_k"]-1/x["original_k"],ROOT2**2/K)
    assert ROOT2*29.56<60


def test_packet_does_not_disclose_distal():
    data = np.zeros((12824,8))
    data[:,3] = 2
    first = measure(data,77)
    data[:,7] = 3
    second = measure(data,77)
    assert first["packets"]==second["packets"]
    assert first["offline"]!=second["offline"]
    assert abs(first["packets"][-1][2]/(50*ROOT2)-2)<.15


@pytest.mark.parametrize("failure",["loss","stale","sat"])
def test_fail_closed_and_latched(failure):
    rows = [[i,i+2,280] for i in range(6700,6800)]
    flags,t = playback(rows,True,failure)
    assert flags[6728] and t==6729 and not any(v for s,v in flags.items() if s>=t)


def test_margin_blocks_declining_reserve():
    m = Monitor(True)
    assert [m.update(i+2,[i,i+2,180]) for i in range(4)]==[False]*3+[True]
    assert not m.update(6,[4,6,100]) and m.trip==6
