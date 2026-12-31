import mujoco,numpy as np,torch
from dataclasses import replace
from openhand_rl.piano_spool_tendon import SpoolTendonPiano,SpoolParams
from openhand_rl.wrist_antagonist import policy_model

def test_full_hand_cables_are_pull_only_and_no_direct_servo_force():
    torch.manual_seed(4)
    p=SpoolTendonPiano(roll_net=policy_model(),driven=(0,1,2,3,4),pitch=True,
        spool=replace(SpoolParams(),joint_kp_scale=.12,joint_kd_scale=.18,spool_kp=.04,spool_kd=.003))
    assert len(p.pulls)==44 and len(p.spq)==44 and len(p.driven_q)==22
    assert all(p.model.actuator_trntype[i]==mujoco.mjtTrn.mjTRN_TENDON for i in p.pulls)
    assert p.pitch_q not in p.pq and p.pitch_q!=p.roll_q
    p.start_realism();p.set_pitch(.15)
    for _ in range(250):p.step()
    rep=p.drive_report()
    assert rep['max_proxy_force']==0 and rep['tendon_torque_max_error_Nm']<1e-7
    assert rep['min_tension_N']>=0 and rep['max_tension_N']<=p.spool.max_tension_N
    assert rep['max_motor_torque_Nm']<=p.spool.motor_stall_Nm+1e-8
    assert abs(p.data.qpos[p.pitch_q])>.01 and rep['spool_limit_samples']==0

def test_randomized_spool_profiles_repeatable():
    assert SpoolParams.sample(np.random.default_rng(9))==SpoolParams.sample(np.random.default_rng(9))
