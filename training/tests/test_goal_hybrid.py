import numpy as np
import torch
from openhand_rl.goal_hybrid import TargetNet,HybridPolicy,teacher_target,servo_numpy
from openhand_rl.goal_env import GoalEnv
from openhand_rl.model import Scenario

def test_hybrid_observation_action_and_targets():
    e=GoalEnv()
    o,_=e.reset(seed=8451,options={"goal":"GRASP","scenario":Scenario()})
    m=TargetNet()
    assert m({k:torch.from_numpy(v).unsqueeze(0) for k,v in o.items()}).shape==(1,2)
    assert e.action_space.contains(HybridPolicy(m).predict(o)[0])
    assert e.action_space.contains(servo_numpy(o,teacher_target(o)))
    assert np.isclose(teacher_target(o)[0]*12,4.5)
    o,_=e.reset(seed=8451,options={"goal":"HOLD","scenario":Scenario()})
    assert teacher_target(o)[0]*12>=6.5-1e-5
    e.close()
