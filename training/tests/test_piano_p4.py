import torch
from openhand_rl.piano_p4 import MovingPiano,FINGERS,run_groups,fixtures,DEV_SEED
class Teacher(torch.nn.Module):
    def forward(self,x):
        return torch.where(x[:,0:1]>.5,-x[:,1:2],torch.ones_like(x[:,0:1])*.8)
def test_mobile_hand_dof_and_reach():
    p=MovingPiano()
    assert p.model.nu==24
    assert len(p.digits)==5
    pose=p.plan(2,61,.22)
    assert pose[1]>.01 and pose[2]>.09
def test_mixed_key_at_nonzero_wrist():
    r=run_groups([[(1,60,.16,.11),(2,61,.16,.11)]],Teacher())
    assert r["success"],r
    assert len(r["score"]["matches"])==4
    assert all(abs(x["actual_on_yaw_deg"])>8 for x in r["targets"])
def test_frozen_fixture_varies_wrist_and_digits():
    jobs=fixtures(DEV_SEED,2)
    assert len(jobs)==8
    assert all(len(groups)>=2 for mode,j,groups,params in jobs)
