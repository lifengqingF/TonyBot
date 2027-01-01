import json
import pytest
from openhand_rl.semantic_candeur import SCORE, plan, midi, release_audit, Opening

score = json.loads(SCORE.read_text(encoding="utf-8-sig"))
bars = score["bars"]


def test_manual_pitch_audit():
    # Second reading in sounding numbers. Zero denotes a rest, upper voice first.
    audit = [
        [79,76,74,72]*2, [84,81,79,77]*2,
        [79,76,74,72,71,72,76,77], [79,76,74,72,71,72,74,76],
        [79,77,76,74]*2, [77,76,74,72]*2, [71,69,72,71,74,72,71,69],
        [67,71,72,74,67,0], [77,74,72,71]*2, [72,76],
        [77,74,72,71]*2, [72,76], [79,78]+[0,75,74,72]*2,
        [81,79,72,74,77,76,67,69], [72,71,67,69,72,71,76,74],
        [72,72,0], [72,71,72,74,76,77,79,72], [77,74,72,71]*2,
        [72,71,72,74,76,77,79,72], [77,74,72,71]*2, [72,0,0],
        [67,72,76,0], [64,72]]
    assert [[0 if e["pitch"]=="rest" else midi(e["pitch"]) for e in b["events"]]
            for b in bars] == audit
    assert [e.get("tie") for e in bars[15]["events"]] == ["start","stop",None]
    assert score["play_order"] == list(range(1,9))*2+list(range(9,17))+list(range(9,16))+list(range(17,24))


def test_complete_voices():
    for i,b in enumerate(bars,1):
        assert b["measure"] == i
        voices = {}
        for e in b["events"]:
            if e["pitch"]!="rest":
                assert (e["printed"] is None) != (e["inferred"] is None)
                assert 1 <= (e["printed"] or e["inferred"]) <= 5
            t = 2*(e["beat"]-1)
            assert t == int(t)
            voices.setdefault(e["voice"],set()).add((int(t),e["duration8"]))
        for spans in voices.values():
            assert sorted(k for a,n in spans for k in range(a,a+n)) == list(range(8))


def test_positions():
    task = plan(dict(count=16))
    second = plan(dict(count=8,start=2))
    assert [c.midi for c in task[8:]] == [c.midi for c in second]
    assert [c.name for c in task] == ["little","middle","index","thumb"]*4
    assert task[8].column-second[0].column == pytest.approx(3*26.95)
    assert task[8].on-task[7].on == pytest.approx(.9)
    with pytest.raises(ValueError):
        plan(dict(count=9,start=2))


def test_repeat_requires_new_permission_and_clean_release():
    task = plan(dict(count=8))
    ctrl = Opening(task,None,dict(policy="slow"))
    ctrl.ready.add(0)
    assert 4 not in ctrl.ready
    events = [dict(type="key_off",midi=79,time_s=.71)]
    spans = [[940,1330,"little_pad","piano_key_79_surface_0"],
             [8140,8530,"little_pad","piano_key_79_surface_0"]]
    assert not release_audit(task,events,spans)
    spans.insert(1,[1600,1640,"little_pad","piano_key_79_surface_0"])
    assert len(release_audit(task,events,spans)) == 1


def test_return_score_audit():
    # Read from the first system of printed page 2.
    for bar,last,printed in [(3,[76,77],[5,None,None,1,2,1,3,None]),
                             (4,[74,76],[5,None,None,1,2,1,None,None])]:
        cues = plan(dict(policy="track",start=bar,count=8))
        assert [e["printed"] for e in bars[bar-1]["events"]] == printed
        assert [c.midi for c in cues] == [79,76,74,72,71,72]+last
        assert [c.name for c in cues[3:6]] == ["thumb","index","thumb"]
        assert cues[3].column-cues[4].column == pytest.approx(26.95)
    task = plan(dict(policy="track",count=32))
    assert [c.on for c in task] == pytest.approx([.55+.9*i for i in range(32)])
    assert task[16].column == task[0].column
    with pytest.raises(ValueError):
        plan(dict(policy="join",count=32))


@pytest.mark.parametrize("policy", ["track","lead"])
def test_missing_motion_estimate_latches_before_attack(policy):
    spec = dict(policy=policy,count=32)
    ctrl = Opening(plan(spec),None,spec)
    ctrl.visual.last = ctrl.visual.stamp = 7580
    ctrl.command(7586)
    assert ctrl.visual.fault == "missing_trajectory"
    assert ctrl.abort == pytest.approx(7.586)
    ctrl.feedback[7540] = (7580,100,.2,116)
    ctrl.command(7590)
    assert ctrl.visual.fault == "missing_trajectory"

def test_pair_count_does_not_grant_clearance():
    from openhand_rl.candeur_audit import audit
    root = SCORE.parent.parent/"artifacts"/"reduced18"
    def read(folder):
        path = next((root/folder).glob("20312310-*.json"))
        return audit(json.loads(path.read_text())["rows"][0])
    clean, rail = read("rt-fresh"), read("rt-case")
    assert clean["pairs"] == rail["pairs"] == 32
    assert clean["strict"] and not rail["strict"]
    assert rail["spans"] == 56
    assert read("rt-stack")["missing"] == [17]
