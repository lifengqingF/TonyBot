import torch
from openhand_rl.piano_thumb_t3 import FixedTask,crossover,NOTES,FINGERS,Cue
class Teacher(torch.nn.Module):
    def forward(self,x):
        return torch.where(x[...,0:1]>.5,-x[...,1:2],torch.ones_like(x[...,0:1])*.8)
def test_fixed_five_actual_contact():
    net=Teacher();p=FixedTask(net,net)
    p.play([Cue(n,.173,.333) for n in NOTES],{d:.16 for d in FINGERS})
    r=p.report();assert r["success"],r
    assert len(r["score"]["matches"])==10
def test_adjacent_undercrossing_actual_fixed_palm():
    net=Teacher();r=crossover(net,net)
    assert r["success"],r
    assert r["crossing_actual"] and r["min_vertical_separation_at_index_plane_mm"]>15.
    assert len(r["score"]["matches"])==8
