import json
import pytest
from openhand_rl.candeur_duet import Duet,plan,SCORE
from openhand_rl.semantic_views import Calibration,Feature,View,Packet


def make():
    spec = dict(policy="duet",segment="phrase",shape="lift")
    root = SCORE.parent.parent/"artifacts"/"reduced18"/"du-final"
    row = json.loads(next(root.glob("*20312820-reference.json")).read_text())["rows"][0]
    sem = row["config"]["semantic"]
    ctrl = Duet(plan(spec),tuple(Calibration(**c) for c in sem["calibration"]),spec)
    def parse(f):
        return Feature(**{k:tuple(v) if isinstance(v,list) else v for k,v in f.items()})
    def packet(stamp,delay):
        p = next(p for p,_ in sem["samples"] if p["views"][0]["capture_ms"]==stamp)
        return Packet(stamp+delay,tuple(View(v["name"],stamp,tuple(map(parse,v["features"])))
                                       for v in p["views"]))
    return ctrl,packet


@pytest.mark.parametrize("delay",[20,40,45])
def test_measured_handoff(delay):
    ctrl,packet = make()
    ctrl.observe_packet(packet(15600,delay))
    assert ctrl.motion is None
    ctrl.observe_packet(packet(15640,delay))
    assert -.2<=ctrl.motion<=.2
    assert ctrl.samples[15640][0]==15640+delay
    assert not ctrl.visual.fault
    assert not ctrl.ready.intersection({8,9})


def test_missing_previous_exposure_forces_abort():
    ctrl,packet = make()
    ctrl.ready.update(range(11))
    ctrl.observe_packet(packet(15640,40))
    ctrl.command(15686)
    assert ctrl.visual.fault=="missing_transfer"
    assert ctrl.abort==pytest.approx(15.686)


def test_delayed_or_reordered_exposure_cannot_arm_correction():
    ctrl,packet = make()
    ctrl.observe_packet(packet(15600,40))
    ctrl.observe_packet(packet(15640,46))
    assert ctrl.motion is None and ctrl.visual.fault=="age"
    ctrl,packet = make()
    ctrl.observe_packet(packet(15640,20))
    ctrl.observe_packet(packet(15600,40))
    assert ctrl.motion is None and ctrl.visual.fault=="order"


def test_motion_trim_changes_only_arriving_motor():
    import numpy as np
    ctrl,packet = make()
    ctrl.ready.update(range(11))
    ctrl.visual.stamp = ctrl.visual.last = 15710
    ctrl.motion = -.2
    lower = ctrl.command(15710)
    ctrl.motion = .2
    upper = ctrl.command(15710)
    assert np.flatnonzero(lower-upper).tolist()==[6]
    assert 0 < lower[6]-upper[6] <= .018001


def test_isolated_probe_cannot_substitute_for_permission():
    ctrl,packet = make()
    spec = dict(policy="duet",segment="chord",shape="p1")
    isolated = Duet(plan(spec),ctrl.cal,spec)
    for stamp in (1240,1260):
        isolated.observe_packet(packet(stamp,40))
    assert 0 <= isolated.motion <= 1
    assert not isolated.ready
    isolated.command(1300)
    assert isolated.visual.fault=="unready"


def test_late_isolated_probe_does_not_apply_current():
    ctrl,packet = make()
    spec = dict(policy="duet",segment="chord",shape="p2")
    isolated = Duet(plan(spec),ctrl.cal,spec)
    isolated.ready.update([0,1])
    isolated.observe_packet(packet(1260,40))
    isolated.command(1306)
    assert isolated.visual.fault=="missing_transfer"
    assert isolated.abort==pytest.approx(1.306)
