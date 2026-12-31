from openhand_rl.thumb_pinch import PinchRig,run_pinch,ObjectSpec
import mujoco
def test_pinched_object_free_and_contact_physics():
    p=PinchRig()
    assert p.model.joint("object_free").type==mujoco.mjtJoint.mjJNT_FREE
    assert p.model.neq==0
    assert p.model.nu==25
    assert p.model.body_mass[p.object_body]>0
def test_physical_teacher_lifts_and_releases_low_profile_block():
    r=run_pinch(ObjectSpec())
    assert r["success"],r
    assert r["lift_m"]>=.020 and r["hold_good_samples"]>=570
    assert r["returned_released"] and r["inter_finger_contacts"]==0 and r["wrong_object_contacts"]==0
