import torch
import numpy as np
from openhand_rl.piano_p2 import MultiFingerPiano, FINGER_NOTES, sequences,trial
class Teacher(torch.nn.Module):
    def forward(self,x):
        return torch.where(x[:,0:1]>.5,-x[:,1:2],torch.ones_like(x[:,0:1])*.8)
def test_shared_palm_and_crosscollision():
    p=MultiFingerPiano()
    assert p.model.nu==6
    a,b=[p.pad[n] for n in FINGER_NOTES]
    assert p.model.geom_contype[a]&p.model.geom_conaffinity[b]
    assert p.model.geom_contype[b]&p.model.geom_conaffinity[a]
    assert not p.model.geom_contype[a]&p.model.geom_conaffinity[a]
    assert abs(p.data.site_xpos[p.tip[FINGER_NOTES[0]]][0]-p.data.site_xpos[p.tip[FINGER_NOTES[1]]][0])>.02
def test_physical_repeated_and_simultaneous():
    for mode in ("repeat_left","simultaneous"):
        r=trial(sequences(mode),Teacher())
        assert r["success"],r
        assert len(r["score"]["matches"])==16
        assert r["finger_collision_samples"]==0
