import mujoco
import torch
from openhand_rl.piano_tendon_scale import TendonPiano
from openhand_rl.wrist_antagonist import policy_model

def test_tendon_axis_physical_and_separate_from_yaw():
    torch.manual_seed(4)
    p=TendonPiano(roll_net=policy_model())
    assert p.roll_q not in p.pq and p.roll_v not in p.pv
    assert p.model.nq==len(p.notes)+26
    assert all(p.model.actuator_trntype[i]==mujoco.mjtTrn.mjTRN_TENDON for i in p.roll_act)
    assert p.moment()[0]*p.moment()[1]<0
    assert not any(p.model.actuator(i).name=='axial_roll_servo' for i in range(p.model.nu))
