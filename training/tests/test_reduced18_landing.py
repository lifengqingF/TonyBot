import pytest
from openhand_rl.semantic_candeur import Opening, plan


def controller(start=5):
    spec = dict(start=start, count=29 if start==5 else 61, centered=True,
                touch="sense", policy="lead", setback_mm=7)
    return Opening(plan(spec), None, spec)


def positions(mm):
    return {n: ((x+mm)*.001,0,0) for n,x in
            zip(("index","ring","little"),(-94,-47,-23.5))}


@pytest.mark.parametrize("start",[1,5])
def test_measured_landing(start):
    ctrl = controller(start)
    cue = ctrl.task[48-ctrl.offset]
    assert cue.name=="middle" and cue.midi==71
    assert round(cue.on*1000)==ctrl.arrival
    t = ctrl.arrival-150
    ctrl.estimate_landing(positions(5),t-40,t)
    noisy = positions(1)
    noisy["index"] = (0.,0.,0.)
    ctrl.estimate_landing(noisy,t,t+40)
    assert ctrl.trim==pytest.approx(.032)
    assert ctrl.feedback[t]==pytest.approx([t+40,1.,-.1,-4.,.032])
    assert not ctrl.ready


def test_velocity_and_missing_markers():
    ctrl = controller()
    t = ctrl.arrival-150
    ctrl.estimate_landing(positions(-3),t-40,t)
    ctrl.estimate_landing(positions(1),t,t+20)
    assert ctrl.trim==0
    ctrl = controller()
    ctrl.estimate_landing(positions(1),t-40,t)
    missing = positions(0)
    del missing["ring"]
    ctrl.estimate_landing(missing,t,t+40)
    ctrl.visual.last = ctrl.visual.stamp = t+40
    ctrl.command(t+46)
    assert ctrl.visual.fault=="missing_trajectory"
    assert not ctrl.ready and ctrl.trim==0


def test_roi_exception_rejects_whole_exposure():
    from openhand_rl.semantic_candeur import capture_or_missing
    from openhand_rl.semantic_views import Packet
    class Pipe:
        error = "outside calibrated marker size envelope"

        def capture(self,*args):
            raise ValueError(self.error)

    pipe = Pipe()
    config = {}
    views = capture_or_missing(pipe,None,None,None,20,config)
    assert config["invalid_envelope_ms"]==[20]
    assert all(f.status=="missing" and f.center_px is None for v in views for f in v.features)
    ctrl = controller()
    ctrl.cal = ()
    assert ctrl.observe_packet(Packet(40,views))=={}
    assert ctrl.visual.fault=="identity"
    pipe.error = "unexpected"
    with pytest.raises(ValueError,match="unexpected"):
        capture_or_missing(pipe,None,None,None,40,config)


@pytest.mark.parametrize("variant", ["settleLeft","paired"])
def test_opposition_uses_fresh_observed_alignment(variant):
    import json
    from openhand_rl.semantic_candeur import SCORE
    from openhand_rl.semantic_views import Calibration, Feature, View, Packet
    root = SCORE.parent.parent/"artifacts"/"reduced18"/"land-park"
    row = json.loads(next(root.glob("*.json")).read_text())["rows"][0]
    sem = row["config"]["semantic"]
    spec = dict(row["config"]["piece"], touch=variant)
    ctrl = Opening(plan(spec),tuple(Calibration(**c) for c in sem["calibration"]),spec)
    # A recorded exposure before F5. Discard saved triangulation entirely.
    packet = next(p for p,_ in sem["samples"] if p["receipt_ms"]==10260)
    def parse(f):
        return Feature(**{k:tuple(v) if isinstance(v,list) else v for k,v in f.items()})
    views = tuple(View(v["name"],v["capture_ms"],tuple(map(parse,v["features"])))
                  for v in packet["views"])
    ctrl.observe_packet(Packet(10260,views))
    assert ctrl.ready=={11}
    assert ctrl.opposition[11]==pytest.approx(.004*(ctrl.permissions[0][-1]-1))
    assert 0 < ctrl.opposition[11] <= .024
    ctrl.observe_packet(Packet(10261,views))
    assert ctrl.visual.fault=="order"


def test_landing_trim_changes_only_yaw_current():
    import numpy as np
    ctrl = controller()
    ctrl.feedback[14800] = (14840,2.,-.1,-3.,.032)
    ctrl.visual.last = ctrl.visual.stamp = 15020
    before = ctrl.command(15020)
    ctrl.trim = .032
    delta = ctrl.command(15020)-before
    assert np.flatnonzero(delta).tolist()==[11]
    assert delta[11]==pytest.approx(-.032)


def test_missing_right_measurement_stops_paired_only():
    for name in ("paired","settleLeft"):
        spec = dict(start=1,policy="lead",count=61,touch=name,centered=True)
        ctrl = Opening(plan(spec),None,spec)
        ctrl.feedback[7540] = (7580,130.,.1,139.)
        ctrl.visual.last = ctrl.visual.stamp = 9340
        ctrl.command(9346)
        assert ctrl.visual.fault == ("missing_trajectory" if name=="paired" else None)


def test_repeat_uses_original_registration_and_rest():
    spec = dict(policy="lead",touch="paired",centered=True,start=1)
    original = plan(dict(spec,count=61))
    repeated = plan(dict(spec,count=69,repeat=True))
    assert repeated[:61]==original
    assert repeated[61].on-original[-1].on==pytest.approx(3.6)
    for first,again in zip(original[:8],repeated[61:],strict=True):
        assert (again.name,again.midi,again.column)==(first.name,first.midi,first.column)
        assert again.on-first.on==pytest.approx(57.6)
    with pytest.raises(ValueError):
        plan(dict(spec,count=70,repeat=True))


def test_home_is_slewed_after_release_and_needs_new_permissions():
    spec = dict(policy="lead",touch="paired",start=1,count=69,repeat=True,centered=True)
    ctrl = Opening(plan(spec),None,spec)
    ctrl.feedback = {t: (t+20,0.,0.,0.) for t in (7540,9300,14720,43600)}
    ctrl.ready.update(range(61))
    ctrl.trim = .026
    for t,expected in [(55050,.414),(55810,.207),(56570,0.),(58150,0.)]:
        ctrl.visual.last = ctrl.visual.stamp = t
        a = ctrl.command(t)
        assert a[11]==pytest.approx(expected)
        assert a[6]==pytest.approx(-.05)
        assert not ctrl.visual.fault
