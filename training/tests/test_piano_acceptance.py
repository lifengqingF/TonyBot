import pytest
from openhand_rl.piano_acceptance import Cue,match_events,run_case

def test_match_never_reuses_note_on_or_off():
    cues=[Cue(60,.2,.6),Cue(60,1.,1.4)]
    events=[{"midi":60,"type":"key_on","time_s":.33},{"midi":60,"type":"key_off","time_s":.75},
            {"midi":62,"type":"key_on","time_s":1.13},{"midi":60,"type":"key_off","time_s":1.6}]
    s=match_events(cues,events)
    assert len(s["matches"])==3 and len(s["missing"])==1
    assert len(s["extras"])==1 and len(s["wrong_keys"])==1

def test_idle_and_same_key_rearms():
    idle=run_case("idle",[])
    assert idle["success"] and idle["score"]["observed"]==0
    double=run_case("double",[Cue(64,.183,.713),Cue(64,1.104,1.694)])
    assert double["success"],double
    assert double["score"]["observed"]==4
