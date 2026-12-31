from openhand_rl.piano_p3 import NOTES,make_cases,DEV_SEED
from openhand_rl.piano_p2 import MultiFingerPiano,trial,Cue
import torch
class Teacher(torch.nn.Module):
    def forward(self,x):
        return torch.where(x[:,0:1]>.5,-x[:,1:2],torch.ones_like(x[:,0:1])*.8)
def test_five_actual_independent_fingers_and_collision_masks():
    p=MultiFingerPiano(notes=NOTES)
    assert p.model.nu==15
    for i,n in enumerate(NOTES):
        for m in NOTES[i+1:]:
            a,b=p.pad[n],p.pad[m]
            assert p.model.geom_contype[a]&p.model.geom_conaffinity[b]
            assert p.model.geom_contype[b]&p.model.geom_conaffinity[a]
def test_five_simultaneous_physical():
    cs=[Cue(n,.173,.333) for n in NOTES]
    r=trial(cs,Teacher(),notes=NOTES)
    assert r["success"],r
    assert len(r["score"]["matches"])==10
    assert r["finger_collision_samples"]==0
def test_fixture_covers_all_group_sizes():
    cases=make_cases(DEV_SEED,2)
    assert len(cases)==8
    for mode,j,level,cues,kw in cases:
        if mode=="random_mixed":
            assert len(cues)==30
