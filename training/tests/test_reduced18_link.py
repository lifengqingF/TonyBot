import numpy as np
import pytest
import mujoco as mj
from openhand_rl.candeur_duet import plan
from openhand_rl.candeur_link import AXES,record
from openhand_rl.semantic_candeur import keyboard
from openhand_rl.route_screen import fixture


def test_transmission_at_rest():
    p,_ = keyboard(20313820,42,.675,fixture("stage2","reference").mount,
                   dict(segment="probe",pose="long",setback_mm=7))
    cfg = {}
    record(p,0,cfg)
    row = cfg["pitch_audit"][0]
    assert p.model.nu==18 and row["branch_N"]["elbow_return"]==pytest.approx(4.5)
    assert row["branch_N"]["passive_pitch_elbow_hinge_1"]==pytest.approx(20)
    assert row["75"]["front_mm"]>14
    for i,name in enumerate(AXES):
        d = p.data
        joint = d.joint(name)
        joint.qpos[0] = 1e-6
        mj.mj_forward(p.model,d)
        delta = d.geom("middle_pad").xpos*1000-row["75"]["xyz_mm"]
        joint.qpos[0] = 0
        assert np.allclose(delta/1e-6,np.asarray(row["75"]["J_mm_rad"])[:,i],atol=.001)


def test_shared_voice_clock():
    a,b = plan(dict(segment="entry13",pose="long",shape="duo1"))
    assert (a.midi,b.midi)==(79,75)
    assert a.on==5 and b.on==pytest.approx(5.9)
    assert a.hold==3.6 and b.hold==.9
    with pytest.raises(ValueError):
        plan(dict(segment="entry13",pose="arc",shape="duo1"))
