from openhand_rl.dynamic_aperture import targets
from openhand_rl.key_patch import Corridor,displacement
from openhand_rl.semantic_views import VIEWS,Calibration
from openhand_rl.candeur_reference import FRAME
import numpy as np
import pytest


def test_guard_fits_front_geometry():
    assert len(targets())==28 and len(targets(True))==49
    for x,y,z in targets()+targets(True):
        assert abs(x)+2<11.25
        assert (y==0 and -8<=z<=-2) or (z==0 and 2<y<53)
    assert (4,10,0) in targets(True) and (5,16,0) in targets(True)


def test_corridor_requires_three_views_and_both_identities():
    cals = [Calibration(name,320,160,150,(x,0,.32),((1,0,0),(0,-1,0),(0,0,-1)))
            for name,x in zip(VIEWS,(-.1,0,.1))]
    dots = [c.project(v)[0] for c in cals for v in ((-.0195,.010,.033),(-.0185,.016,.033))]
    refs = [c.project(v)[0] for c in cals for v in FRAME]
    assert displacement(cals,100,120,dots,refs,True)==pytest.approx(7)
    assert displacement(cals,100,120,dots[::-1],refs,True) is None
    dots[-1] = None
    assert displacement(cals,100,120,dots,refs,True) is None


def test_missing_history_denies_and_load_trip_limits_slew():
    c = Corridor(())
    c.deliver(6620)
    assert c.current(7100,True)==-.05
    c = Corridor(())
    samples = []
    for ms in range(6600,7400):
        if ms==7120:
            c.trip = ms
        samples.append(c.current(ms,True))
    assert max(samples)==pytest.approx(.365)
    assert min(np.diff(samples))>=-.005001
    assert samples[-1]==pytest.approx(-.05)


def test_head_rejects_obstructions_reference_motion_and_packet_gaps():
    from openhand_rl.optical_probe import NOMINAL,reading,Controller,DIRECTIONS
    raw = NOMINAL.copy()
    raw[0] += 5*NOMINAL[0]/-DIRECTIONS[0,:,2]
    assert reading(raw)==pytest.approx(5.)
    raw[0,1] += 2
    assert reading(raw) is None
    assert reading(NOMINAL+1) is None
    c = Controller(())
    c.pending = [(6708,(6700,NOMINAL.tolist()),0.),(6716,(6708,None),0.)]
    c.deliver(6708)
    assert c.trip is None
    c.deliver(6716)
    assert c.trip==6716


def test_signature_uses_return_and_abstains_on_ambiguous_response():
    from openhand_rl.response_audit import signature
    def response(x,residual=0):
        stamps = range(6300,8001,4)
        rows = [[t,t+8,0.,x if 7100<t<7300 else residual if t>=7600 else 0.,True] for t in stamps]
        current = [[t,0.,.22 if 6800<t<6900 or 7100<t<7300 else 0.] for t in stamps]
        return signature(rows,current)["predicted"]
    assert response(.6)=="earlier"
    assert response(0.)=="later"
    assert response(.2)=="abstain"
    assert response(.6,.2)=="abstain"
    assert signature([],[]) is None
