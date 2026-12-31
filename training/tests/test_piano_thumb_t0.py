import numpy as np
from openhand_rl.piano_p4 import MovingPiano,THUMB_JOINTS
from openhand_rl.piano_thumb_t0 import gestures
def test_actual_25_axes_and_distinct_thumb_geometry():
    old=MovingPiano();new=MovingPiano(opposed_thumb=True)
    assert old.model.nu==24 and new.model.nu==25
    assert len(new.fq[0])==5 and len(new.flex_q[0])==3
    assert all(new.model.joint("finger_0_"+j+"_hinge").id>=0 for j in THUMB_JOINTS)
    assert np.linalg.norm(new.root_offset(0)-old.root_offset(0))>.01
    assert new.model.geom_type[new.pad[0]]!=old.model.geom_type[old.pad[0]]
def test_collision_free_actual_opposition():
    r=gestures();assert r["success"],r
    assert r["phases"][1]["tip_gap_mm"]>40
    assert r["phases"][5]["tip_gap_mm"]<14.2
    assert r["finger_collisions"]==0
