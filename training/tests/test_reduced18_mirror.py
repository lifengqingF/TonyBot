import numpy as np
import pytest
import mujoco as mj

from openhand_rl.hand_mirror import canonical_rays, currents, drill, X
from openhand_rl.candeur_duet import plan
from openhand_rl.semantic_candeur import keyboard
from openhand_rl.route_screen import fixture
from openhand_rl.reduced18_case_boundary import enclose
from openhand_rl.semantic_views import Calibration


def arm(left):
    return keyboard(20313211,42,.675,lambda x: enclose(fixture("stage2","reference").mount(x)),
                    dict(setback_mm=7,mirror=left))[0]


def test_physical_symmetry():
    r,l = arm(False),arm(True)
    assert r.model.nu==l.model.nu==18
    for n,key in r.geometry.items():
        other = l.geometry[124-n]
        assert key.white==other.white
        assert key.x_m==pytest.approx(-other.x_m)
        np.testing.assert_allclose(np.array(key.parts)*[-1,1,1,1],other.parts,atol=1e-12)
    for robot in (r,l):
        # Offline FK check on nonzero angles, never an input to control.
        for i in range(robot.model.njnt):
            j = robot.model.joint(i)
            if not j.name.startswith("piano_") and j.type[0]==mj.mjtJoint.mjJNT_HINGE:
                robot.data.qpos[j.qposadr[0]] += .013*np.cos(i)
        mj.mj_forward(robot.model,robot.data)
    for geom in ("thumb_pad","index_pad","middle_pad","ring_pad","little_pad","wrist_adapter"):
        np.testing.assert_allclose(r.data.geom(geom).xpos*X,l.data.geom(geom).xpos,atol=1e-10)
    np.testing.assert_allclose(r.data.ten_length,l.data.ten_length,atol=1e-10)


def test_survey_mirror():
    cam = Calibration("front",320,160,250.,(.1,.2,.3),tuple(map(tuple,np.eye(3))))
    other, = canonical_rays((cam,))
    point = np.array([.16,.05,.8])
    np.testing.assert_allclose(cam.project(point)[0],other.project(point*X)[0])
    np.testing.assert_allclose(cam.ray((3,7))*X,other.ray((3,7)))


def test_winding():
    a = np.linspace(-.4,.4,18)
    signs = [-1,1]*9
    np.testing.assert_array_equal(currents(currents(a,signs),signs),a)
    for bad in ([1]*17,[0]*18):
        with pytest.raises(ValueError):
            currents(a,bad)
    with pytest.raises(ValueError):
        currents([float("nan")]*18,signs)


def test_score_identity():
    right = plan(dict(segment="phrase"))
    left = drill(right)
    assert len(left)==20
    assert all(a.name==b.name and a.on==b.on and a.hold==b.hold and
               a.midi+b.midi==124 for a,b in zip(right,left))
    assert [a.midi for a in left[8:10]]==[52,48]
