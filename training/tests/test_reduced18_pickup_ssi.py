import numpy as np
from pathlib import Path
from openhand_rl.index_approach import recoil,regulate
from openhand_rl.pickup_screen import validation


def packets():
    return [[t,t+3,t*1000+408,(40-6*max(0,t-6745))%16384,.51,.51,True] for t in range(6735,6861)]


def test_reversal_uses_delivered_samples_and_wraps():
    rows = packets()
    assert recoil(rows,6760) is None
    assert np.isclose(recoil(rows,6761),78*4.4*2*np.pi/16384)
    assert regulate(6775,rows,True)==.075
    assert regulate(6775,rows,False)==0.
    assert regulate(6860,rows,True)==0.
    rows[-1][6] = False
    assert regulate(6775,rows,True)==.075
    assert regulate(6775,rows[1:],True)==0.


def test_invalid_sensor_cannot_add_current():
    for idx,value in [(1,6000),(2,0),(3,16384),(4,.1),(6,False)]:
        rows = packets()
        rows[1][idx] = value
        assert regulate(6775,rows,True)==0.


def test_fixed_rule_matrix():
    runs = list(validation(Path("."),"recoilD"))
    assert len(runs)==14
    assert len({(j[1],j[2],j[4]) for j,adj in runs if adj is None})==12
    assert sorted(adj[2] for _,adj in runs if adj)==[.85,1.15]


def test_pulse_retracts_before_second_winding_peak():
    from openhand_rl.index_approach import pulse
    rows = packets()
    assert pulse(6761,rows,True)==0
    assert 0<pulse(6774,rows,True)<=.075
    assert -.05<pulse(6798,rows,True)<0
    assert pulse(6798,rows,False)==0
    assert pulse(6860,rows,True)==0
    assert pulse(6774,rows[:37],True)==pulse(6774,rows,True)
