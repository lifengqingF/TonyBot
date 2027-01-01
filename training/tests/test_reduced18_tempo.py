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


def test_final_stroke_and_fault_after_release_start():
    c = Tempo("scale",1800)
    c.ready.add(72)
    c.visual.last = 13150
    assert 0<c.command(13150)[6]<=.75
    c = Tempo("cross",1800)
    c.ready.add(65)
    c.visual.last = 2440
    a = c.command(2470)
    b = c.command(2471)
    end = c.command(2500)
    assert c.abort==pytest.approx(2.471)
    assert a[10]>=b[10]>end[10] and end[9]<0


def test_post_release_failure_preserved():
    import json
    from pathlib import Path
    from openhand_rl.tempo_audit import audit
    root = Path(__file__).resolve().parents[1]/"artifacts/reduced18"
    first = audit(root/"tempo-1800-a")
    assert not first["stage_pass"] and first["sustained"]==7
    r = json.loads((root/"tempo-1800-loss/04-loss.json").read_text())["rows"][0]
    assert after_release(r["events"],r["contacts"])==r["late_contacts"]
    assert len(r["late_contacts"])==5 and "recontact" in r["faults"]
    for path in (root/"tempo-1800-b-loss").glob("*.json"):
        row = json.loads(path.read_text())["rows"][0]
        assert not row["passed"] and row["abort"] is not None
        assert not row["late_contacts"]


def test_1800_qualification_and_headroom():
    import json
    from pathlib import Path
    from openhand_rl.tempo_report import render
    from openhand_rl.tempo_audit import audit
    root = Path(__file__).resolve().parents[1]/"artifacts/reduced18"
    qualified = root/"tempo-1800-d"
    a = audit(qualified)
    assert a["stage_pass"] and a["sustained"]==8
    assert a["headroom"]["shoulder_yaw"]["reserve_A"]==pytest.approx(.0545)
    html = render([qualified,root/"tempo-1800-a"])
    assert "Qualified" in html and "Held" in html and "Contact gap" in html
    for path in qualified.glob("*.json"):
        r = json.loads(path.read_text())["rows"][0]
        assert not r["late_contacts"] and not r["clipped"]
        assert all(min(v.values())>=0 for v in r["motors"].values())


@pytest.mark.parametrize("beat",[1800,1500,1200])
def test_yaw_and_current_limits_without_plant(beat):
    c = Tempo("scale",beat)
    c.ready.update(s.midi for s in c.task)
    peak = np.zeros(18)
    for ms in range(0,1250+beat*7,5):
        c.visual.last = ms
        peak = np.maximum(peak,abs(c.command(ms)))
    assert peak.max()<=.75
    assert peak[11]==pytest.approx(.6955 if beat==1800 else .7315)
