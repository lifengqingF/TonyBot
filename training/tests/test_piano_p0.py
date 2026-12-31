from openhand_rl.piano_acceptance import Cue
from openhand_rl.piano_p0 import command,frozen_jobs,run_case
def test_force_guard():
    assert command(.8,False,0,0)==0
    assert command(.8,True,0,0)==.8
    assert 0<command(.8,True,.2,0)<.8
    assert command(.8,True,0,4)<.8
    assert command(.8,True,1,4)==0
def test_frozen_manifest():
    jobs=frozen_jobs()
    assert len(jobs)==200 and sum(len(j[1]) for j in jobs)==1000
    assert jobs==frozen_jobs()
def test_repeat_and_release():
    r=run_case("dev-repeat",[Cue(64,.183,.713),Cue(64,1.104,1.694)],.81)
    assert r["success"],r
    assert r["score"]["observed"]==4
    assert r["peak_contact_N"]<4
