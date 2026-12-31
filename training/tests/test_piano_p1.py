import numpy as np
from openhand_rl.piano_p1 import ik,fk,ArticulatedPiano,teacher_trial,TARGET_Y
def test_kinematic_contact_reach():
    p=ArticulatedPiano()
    assert p.model.nu==3
    for z in (.048,.044,.039,.035):
        assert np.max(abs(fk(ik(TARGET_Y,z))-[TARGET_Y,z]))<1e-9
    assert np.max(abs(p.actual_tip()[1:]-[TARGET_Y,p.rest_z]))<1e-4
def test_actual_teacher_contact():
    r=teacher_trial(.11)
    assert r["success"],r
    assert 88<=r["key_on_velocity_mm_s"][0]<135
    assert r["peak_N"]>0
