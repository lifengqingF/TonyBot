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
    assert ctrl.observe_packet(Packet(40,views))=={}
    assert ctrl.visual.fault=="identity"
    pipe.error = "unexpected"
    with pytest.raises(ValueError,match="unexpected"):
        capture_or_missing(pipe,None,None,None,40,config)
