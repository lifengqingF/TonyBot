import json
import pytest
from openhand_rl.candeur_duet import LH_SCORE,SCORE,plan,approach_gain


def test_lh_staff():
    score = json.loads(LH_SCORE.read_text(encoding="utf8"))
    right = json.loads(SCORE.read_text(encoding="utf-8-sig"))
    assert score["hand"]=="LH" and score["sha256"]==right["sha256"]
    assert score["play_order"]==right["play_order"]
    tied = set()
    for m in score["play_order"]:
        bar = score["bars"][m-1]
        assert bar["measure"]==m
        now = 0
        for e in bar["events"]:
            if not e["chord_order"]:
                assert (e["beat"]-1)*2==now
                now += e["duration8"]
            else:
                assert (e["beat"]-1)*2+e["duration8"]==now
            if e["pitch"]!="rest":
                assert (e["printed"] is None)!=(e["inferred"] is None)
            if e["tie"]=="start":
                tied.add(e["pitch"])
            if e["tie"]=="stop":
                tied.remove(e["pitch"])
        assert now==8
    assert not tied


def test_lh_second_ending():
    cues = plan(dict(segment="lh17"))
    assert [(x.name,x.midi,x.on,x.hold) for x in cues]==[
        ("index",64,1.35,3.6),("ring",60,1.35,3.6)]
    assert [c.column for c in cues]==pytest.approx([c.column for c in plan(dict(segment="chord"))])


def test_phase_age():
    def samples(age,z):
        return {-30:(age,z+4),-10:(age,z+2),10:(age,z)}
    assert approach_gain(samples(20,40))==1
    assert approach_gain(samples(45,38))==0
    assert approach_gain(samples(20,39))>approach_gain(samples(40,39))
    assert approach_gain(samples(46,39)) is None
    assert approach_gain({}) is None
    assert approach_gain(samples(20,float("nan"))) is None
