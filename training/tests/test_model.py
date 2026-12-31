import numpy as np
import mujoco
from openhand_rl.model import Plant, Scenario, CAMERAS, CAMERA_SPEC, reference_drive, stage_command, drive_motor

def run_reference(mu,dt):
    plant=Plant(Scenario(friction=mu),dt=dt,camera_images=False)
    base=None;hold=None;drift=0.;ground=False;minimum=np.inf
    for _ in range(round(5.4/dt)):
        t=plant.data.time
        drive_motor(plant.data,reference_drive(t),stage_command(t))
        mujoco.mj_step(plant.model,plant.data)
        obj,palm,clear=plant.pose()
        rel=obj-palm
        now=plant.data.time
        if now>=1.7-1e-8 and base is None:base=rel.copy()
        if now>=3.4-1e-8:
            if hold is None:hold=rel.copy()
            drift=max(drift,np.linalg.norm(rel-hold));minimum=min(minimum,clear)
            ground|=plant.contacts()[2]>.02
    return float(clear),float(drift),float(np.linalg.norm(rel-base)),bool(ground),minimum

def test_native_browser_reference_parity():
    # Exact previous V2 Wasm test samples in tests.jsonl (default 100g, 16mm drive).
    for dt in (.002,.001):
        lo=run_reference(.08,dt);hi=run_reference(.8,dt)
        assert abs(lo[0]-(-.000013923))<1e-4 and lo[3]
        assert abs(hi[0]-(.07455585 if dt==.002 else .07455324))<1e-4
        assert hi[1]<.003 and hi[2]<.015 and not hi[3] and hi[4]>.008

def test_one_grip_motor_and_camera_basis():
    plant=Plant(Scenario())
    m=plant.model
    assert m.nu==2 and m.ntendon==1
    assert int(m.actuator("one_grasp_motor").id)==1
    assert int(m.actuator("external_lift_stage").id)==0
    assert m.ncam==6
    for name in CAMERAS:
        idx=m.camera(name).id
        _,right,up=CAMERA_SPEC[name]
        mat=plant.data.cam_xmat[idx].reshape(3,3)
        np.testing.assert_allclose(mat[:,0],right,atol=1e-7)
        np.testing.assert_allclose(mat[:,1],up,atol=1e-7)
