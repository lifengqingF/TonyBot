import numpy as np
import pytest
from openhand_rl.five_wrist_goal import FiveWristEnv,teacher_targets,servo,MAX_WRIST_DELTA
from openhand_rl.model import Scenario
@pytest.mark.parametrize("angle",[15,-30,60,-90])
def test_teacher_full_sequence(angle):
    e=FiveWristEnv();o,_=e.reset(seed=10,options={"scenario":Scenario(),"angle_deg":angle})
    done=False
    for _ in range(300):
        a=servo(o,teacher_targets(o));assert e.action_space.contains(a)
        o,r,done,trunc,info=e.step(a);assert e.observation_space.contains(o)
        if done:break
    assert done and info["is_success"],info
    cmds=info["completed_goals"];assert [c["goal"] for c in cmds]==["GRASP","HOLD","ROTATE","RELEASE"]
    assert all(c["is_success"] and not c["drop"] and not c["unsafe"] for c in cmds)
    assert cmds[2]["object_goal_error_deg"]<5 and cmds[2]["local_drift_mm"]<3
    assert cmds[3]["support_s"] is not None and max(cmds[3]["drive_mm"])<=1.
    e.close()

def test_noop_wrist_locked():
    e=FiveWristEnv();o,_=e.reset(seed=2,options={"scenario":Scenario(),"angle_deg":30})
    for _ in range(120):
        a=np.zeros(6,np.float32);a[5]=1.
        o,r,done,_,info=e.step(a)
        assert abs(e.wcmd)<1e-10
        if done:break
    assert done and not info["is_success"]
    e.close()

def test_learned_target_shapes():
    import torch
    from openhand_rl.five_wrist_train import FiveTargetNet,Policy
    e=FiveWristEnv();o,_=e.reset(seed=3,options={"angle_deg":30})
    n=FiveTargetNet();t=n({k:torch.from_numpy(v).unsqueeze(0) for k,v in o.items()})
    assert t.shape==(1,11)
    assert e.action_space.contains(Policy(n).predict(o))
    assert Policy(n).predict(o)[5]==0.
    assert sum(v.size for v in o.values())==791
    e.close()
