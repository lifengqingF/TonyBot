import math
import numpy as np
from openhand_rl.wrist_feasibility import ExtendedPlant,geometry,trial
from openhand_rl.model import Scenario

def test_plant_dimensions_and_semantics():
    p=ExtendedPlant(Scenario(),4,False);assert p.model.nv==15 and p.model.nu==2 and geometry(p).shape==(294,)
    p=ExtendedPlant(Scenario(),4,True);assert p.model.nv==16 and p.model.nu==3
    p=ExtendedPlant(Scenario(),5,True);assert p.model.nv==18 and p.model.nu==7 and geometry(p).shape==(348,)
    before=p.local_pose()[2];p.data.xmat[p.object,0]=0
    assert before[0,0]==1 # saved rotation is a copy, never a mutating MuJoCo view

def test_nominal_wrist_actual_object_rotation():
    for fingers in (4,5):
        r=trial(Scenario(),fingers=fingers,wrist=True,target_deg=30)
        assert r["success"],r
        assert r["object_delta_deg"]>25
        assert r["wrist_error_deg"]<3
        assert r["max_local_drift_mm"]<3
        assert r["min_clear_mm"]>8
