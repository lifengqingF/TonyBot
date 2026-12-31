from dataclasses import replace
import numpy as np
import pytest, torch, mujoco
from openhand_rl.piano_physical_io import PhysicalPlant,EstimatedPiano
from openhand_rl.piano_spool_tendon import SpoolParams
from openhand_rl.piano_realism import Realism
from openhand_rl.wrist_antagonist import policy_model

def test_delivered_frame_no_hidden_truth_and_bounded_commands():
    torch.manual_seed(4)
    nominal=replace(SpoolParams(),wrist_route_radius=.005)
    actual=replace(nominal,wrist_route_radius=.0057,cable_stiffness=2800)
    plant=PhysicalPlant(roll_net=policy_model(),driven=(0,1,2,3,4),pitch=True,
        spool=actual,controller_spool=nominal,profile=Realism(sensor_delay_ms=6),local_feedback=True)
    plant.start_realism()
    commands=[]
    adapter=EstimatedPiano(plant.roll_net,nominal,lambda *args:commands.append(args),1.,2.)
    delivered=plant.sensor_frame();adapter.ingest(delivered)
    before=adapter.data.qpos.copy()
    goal=adapter.palm_pose().copy()
    adapter.set_palm(goal)
    first=commands[-1][1].copy()
    # Freeze delivered frame, change hidden actual qpos and hidden parameters.
    plant.data.qpos[plant.fq[0][0]]+=.2
    plant.data.qpos[plant.qaddr[60]]+=.05
    mujoco.mj_forward(plant.model,plant.data)
    next_observation=plant.sensor_frame()
    assert np.array_equal(next_observation.joint_q,delivered.joint_q)
    assert next_observation.depth==delivered.depth
    adapter.ingest(next_observation)
    assert np.array_equal(before,adapter.data.qpos)
    adapter.set_palm(adapter.palm_pose().copy())
    assert np.array_equal(first,commands[-1][1])
    assert plant.control_parameters()[0].cable_stiffness==nominal.cable_stiffness!=actual.cable_stiffness
    assert not np.array_equal(plant.controller_route,plant.wrist_route)
    # A future key sample must not affect a decision until delivered.
    with pytest.raises(ValueError,match='future'):
        adapter.ingest(replace(delivered,t=.104,sample_t=.106,depth={**delivered.depth,60:.008}))
    assert not adapter._pressed[60]
    adapter.ingest(replace(delivered,t=.106,sample_t=.100,number=delivered.number+1,depth={**delivered.depth,60:.008}))
    assert adapter._pressed[60]
    assert adapter.events[-1]['time_s']==.106
    with pytest.raises(ValueError,match='outside'):
        adapter.set_digit(1,[2.,0.,0.,0.])
    with pytest.raises(ValueError,match='dimension'):
        adapter.set_digit(1,[np.nan,0.,0.,0.])
    # Estimator soft-stop tolerance is recorded; actuator receives clipped value.
    adapter.set_digit(1,[0.,-.551,0.,0.])
    assert commands[-1][2][1]==pytest.approx(-.55)
    assert adapter.range_clip_count==1
    with pytest.raises(RuntimeError):adapter.step()

def test_stiffness_estimator_only_uses_measurement_and_gates():
    from openhand_rl.piano_spool_tendon import CableStiffnessEstimator
    est=CableStiffnessEstimator(2,2400.)
    x=np.array([.001,.001]);z=np.zeros(2);t=np.array([2.,2.8]);mask=np.array([True,True])
    for _ in range(500):est.update(x,z,t,0.,.001,mask)
    assert np.allclose(est.value,[2000.,2800.],atol=3)
    assert np.all(est.samples==500)
    old=est.value.copy()
    est.update(x,np.array([.01,.01]),t,0.,.001,mask)
    est.update(x,z,t,.1,.001,mask)
    est.update(x,z,np.zeros(2),0.,.001,mask)
    assert np.array_equal(est.value,old)
