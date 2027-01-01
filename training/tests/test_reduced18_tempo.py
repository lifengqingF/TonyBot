import numpy as np
import pytest
from openhand_rl.reduced18_tempo import after_release
from openhand_rl.reduced18_tempo_policy import Tempo,schedule
from openhand_rl.reduced18_octave_policy import Octave
from openhand_rl.reduced18_sight import NAMES,Spot


def test_audit_all_releases_even_with_aborted_sequence():
    partial = [{"type":"key_on","midi":65,"time_s":.3},
               {"type":"key_off","midi":65,"time_s":.46}]
    correct = [510,890,"thumb_pad","piano_key_65_surface_0"]
    wrong = [950,958,"index_bone0","piano_key_65_surface_1"]
    lingering = [900,924,"thumb_pad","piano_key_65_surface_0"]
    assert after_release(partial,[correct])==[]
    late = after_release(partial,[correct,wrong,lingering])
    assert [e["kind"] for e in late]==["new","continued"]
    assert late[0]["geom"]=="index_bone0"


def test_beat_and_local_commands():
    for beat in [2000,1800,1500,1200]:
        cues = schedule("scale",beat)
        assert [c.midi for c in cues]==[60,62,64,65,67,69,71,72]
        assert np.allclose(np.diff([c.on for c in cues]),beat/1000)
    with pytest.raises(ValueError):
        schedule("scale",1000)
    # Nominal 2 s commands must remain equivalent on the frozen schedule.
    old,new = Octave("scale"),Tempo("scale",2000)
    for ms in range(0,15200,10):
        spots = tuple(Spot(name,ms,20*i,0.) for i,name in enumerate(NAMES))
        for c in (old,new):
            c.observe(ms,spots)
            c.ready.update(s.midi for s in c.task)
        assert np.allclose(old.command(ms),new.command(ms))


def test_recovery_preserves_inactive_lift():
    c = Tempo("cross",1800)
    c.ready.add(65)
    c.visual.last = 2380
    before = c.command(2380)
    c.command(2411)
    after = c.command(2500)
    assert before[9]>0 and after[9]<0
    assert np.allclose(after[:8:2],before[:8:2])
    assert c.abort==pytest.approx(2.411)
    assert np.array_equal(c.command(4000),after)
