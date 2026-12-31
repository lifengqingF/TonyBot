import torch
from openhand_rl.piano_thumb_t1 import Teacher,samples,TRAIN_SEED
from openhand_rl.piano_p4 import run_groups
def test_thumb_teacher_contact_and_recording():
    t=Teacher()
    r=run_groups([[(0,61,.19,.10)]],t,opposed_thumb=True,thumb_net=t,record_thumb=True)
    assert r["success"],r
    assert len(r["score"]["matches"])==2 and len(r["thumb_examples"])>100
    assert len(r["thumb_examples"][0][0])==14
    assert 88<=r["events"][0]["velocity_mm_s"]<135
def test_six_independent_key_color_velocity_cohorts():
    cs=samples(TRAIN_SEED,2)
    assert len(cs)==12
    assert len({(c[0],c[1]) for c in cs})==6
