import math
import numpy as np
import pytest

from openhand_rl.piano import (Piano,PianoKeyParams,piano_geometry,FIRST_MIDI,LAST_MIDI,
                               WHITE_PITCH_M,G,_depth)


def test_layout_full_keyboard():
    keys=piano_geometry()
    assert len(keys)==88 and sum(k.white for k in keys)==52
    assert sum(not k.white for k in keys)==36
    assert keys[0].midi==FIRST_MIDI and keys[0].name=="A0"
    assert keys[-1].midi==LAST_MIDI and keys[-1].name=="C8"
    whites=[k for k in keys if k.white]
    np.testing.assert_allclose(np.diff([k.x_m for k in whites]),WHITE_PITCH_M,atol=1e-12)
    by={k.midi:k for k in keys}
    for k in keys:
        if not k.white:
            assert k.x_m==pytest.approx((by[k.midi-1].x_m+by[k.midi+1].x_m)/2)
            assert k.top_z_m>by[k.midi-1].top_z_m
            assert k.front_y_m>by[k.midi-1].front_y_m
        assert k.lever_m>0
    assert len(piano_geometry(60,72))==13


@pytest.mark.parametrize("note",[60,61])
def test_nominal_touchweight_and_return(note):
    p=Piano(60,62)
    p.step({note:49/1000*G},steps=800)
    assert abs(p.depth_m(note))<.0001
    assert not p.events
    p.step({note:51/1000*G},steps=800)
    assert p.depth_m(note)==pytest.approx(.010,abs=.0001)
    assert p.events[-1]["type"]=="key_on"
    p.step({note:26/1000*G},steps=500)
    assert p.depth_m(note)>.009
    assert len(p.events)==1
    p.step({note:24/1000*G},steps=750)
    assert abs(p.depth_m(note))<.0001
    assert [e["type"] for e in p.events]==["key_on","key_off"]
    assert p.snapshot([note])["keys"][0]["contact_force_N"]==0.
    for other in set(p.notes)-{note}:
        assert abs(p.depth_m(other))<.0001
    expected=p.params.dip_mm/1000
    assert _depth(p.geometry[note],p.weight_stats[note]["dip_angle_rad"])==pytest.approx(expected)


def test_adjustable_weights_and_dip():
    p=Piano(60,60,PianoKeyParams(downweight_g=65,upweight_g=35,dip_mm=9.5))
    p.step({60:60/1000*G},steps=600)
    assert abs(p.depth_m(60))<.0001
    p.step({60:70/1000*G},steps=600)
    assert p.depth_m(60)==pytest.approx(.0095,abs=.0001)
    assert p.events[-1]["type"]=="key_on"
    p.step({60:38/1000*G},steps=500)
    assert p.depth_m(60)>.009
    p.step({60:30/1000*G},steps=600)
    assert abs(p.depth_m(60))<.0001
    assert p.events[-1]["type"]=="key_off"


def test_two_physical_probe_contacts_independent():
    p=Piano(60,72,probe_notes=(60,64,67))
    p.step(probe_forces_N={60:.72,64:.66},steps=350)
    obs={k["midi"]:k for k in p.snapshot()["keys"]}
    assert obs[60]["depth_mm"]>9.8 and obs[64]["depth_mm"]>9.8
    assert obs[60]["contact_force_N"]>.2 and obs[64]["contact_force_N"]>.2
    assert all(abs(k["depth_mm"])<.1 and not k["pressed"] for n,k in obs.items() if n not in (60,64))
    assert {e["midi"] for e in p.events if e["type"]=="key_on"}=={60,64}
    p.step(probe_forces_N={64:.66},steps=250)
    obs={k["midi"]:k for k in p.snapshot()["keys"]}
    assert abs(obs[60]["depth_mm"])<.1 and obs[64]["pressed"]
    p.step(steps=400)
    assert not any(k["pressed"] for k in p.snapshot()["keys"])
    assert {e["midi"] for e in p.events if e["type"]=="key_off"}=={60,64}
    assert len(p.events)==4


def test_full_model_manifests_and_limits():
    p=Piano()
    m=p.manifest()
    assert m["nv"]==88 and m["nq"]==88
    assert len(m["keys"])==88
    assert len({k["dof_address"] for k in m["keys"]})==88
    assert all(k["rear_counterweight_kg"]>0 for k in m["keys"])
    with pytest.raises(ValueError):
        Piano(20,40)
    with pytest.raises(ValueError):
        PianoKeyParams(downweight_g=20,upweight_g=30).validate()
    with pytest.raises(ValueError):
        p.step({20:1})
    with pytest.raises(ValueError):
        p.step({60:float("nan")})
