import mujoco,numpy as np,torch
from dataclasses import replace
from openhand_rl.piano_spool_tendon import SpoolParams,SpoolTendonPiano
from openhand_rl.piano_spool_realism import RealisticSpoolPiano,SupplyLimits
from openhand_rl.piano_spool_coupling_probe import static_sweep
from openhand_rl.piano_realism import Realism
from openhand_rl.wrist_antagonist import policy_model

def test_wrist_route_and_static_payout_geometry():
    torch.manual_seed(4)
    p=SpoolTendonPiano(roll_net=policy_model(),driven=(0,1,2,3,4),pitch=True,
        spool=replace(SpoolParams(),wrist_route_radius=.005),payout_compensation=True)
    p.start_realism()
    r=static_sweep(p)
    assert abs(r['max_finger_length_range_mm']-2.3)<1e-9
    assert r['max_corrected_finger_length_range_mm']<1e-8
    assert np.allclose(r['pitch_tendon_length_range_mm'],[7.36,7.36])
    p.set_pitch(.1)
    for _ in range(50):p.step()
    d=p.drive_report();assert d['max_proxy_force']==0 and d['tendon_torque_max_error_Nm']<1e-7

def test_realistic_transport_and_power_cap():
    torch.manual_seed(4)
    p=RealisticSpoolPiano(roll_net=policy_model(),driven=(1,),pitch=True,
        spool=replace(SpoolParams(),wrist_route_radius=.005,joint_kp_scale=.12,joint_kd_scale=.18,spool_kp=.04,spool_kd=.003),
        profile=Realism(command_delay_ms=4,sensor_delay_ms=4),supply=SupplyLimits(bus_W=2.),
        local_feedback=True,payout_compensation=True,seed=9)
    p.start_realism()
    p.set_pitch(.12)
    for _ in range(4):p.step()
    assert abs(p.command_fifo[0][-1])<1e-9
    p.step();assert abs(p.command_fifo[0][-1]-.12)<1e-9
    assert p.sensor_fifo[0]['number']<p.sensor_fifo[-1]['number']
    motor=p.constrain_motor_command(np.full(len(p.motors),p.spool.motor_stall_Nm))
    draw=p._electrical(motor,p.data.qvel[p.spv])[0].sum()
    assert draw<=p.supply.bus_W+1e-9
    assert p.bus_limited_ticks>0 and p.drive_report()['max_proxy_force']==0
