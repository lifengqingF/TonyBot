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


def test_registered_chord():
    from openhand_rl.piano import piano_geometry
    keys = {k.midi:k for k in piano_geometry(45,76)}
    assert keys[60].x_m==pytest.approx(0.)
    assert keys[64].x_m==pytest.approx(.047)


def test_phase_missing_latches():
    from openhand_rl.candeur_duet import Duet
    spec = dict(policy="duet",shape="load2",segment="phrase")
    driver = Duet(plan(spec),None,spec)
    driver.visual.tick = lambda ms: None
    driver.ready.add(0)
    driver.command(1406)
    assert driver.visual.fault=="missing_phase"
    assert driver.abort==pytest.approx(1.406)


def test_no_gain_matches_existing_controller():
    from openhand_rl.candeur_duet import Duet
    import numpy as np
    def make(shape):
        spec = dict(policy="duet",shape=shape,segment="phrase")
        driver = Duet(plan(spec),None,spec)
        driver.visual.tick = lambda ms: None
        driver.ready.update(range(20))
        driver.reference.deadlines.clear()
        driver.advance = 0.
        return driver
    base,target = make("early2"),make("load2")
    for ms in (4020,8540,15500):
        np.testing.assert_array_equal(base.command(ms),target.command(ms))
    target.advance = 1.
    assert target.command(22940)[0]>base.command(22940)[0]


def test_release_leaves_target_and_attack_unchanged():
    from openhand_rl.candeur_duet import Duet
    import numpy as np
    def make(shape):
        spec = dict(policy="duet",shape=shape,segment="lh17")
        driver = Duet(plan(spec),None,spec)
        driver.visual.tick = lambda ms: None
        driver.ready.update((0,1))
        driver.reference.deadlines.clear()
        return driver
    base,target = make("load2"),make("tail5")
    assert base.task==target.task
    for ms in (1320,4000,5100):
        np.testing.assert_array_equal(base.command(ms),target.command(ms))
    delta = target.command(4880)-base.command(4880)
    assert np.flatnonzero(delta).tolist()==[4] and delta[4]>0
