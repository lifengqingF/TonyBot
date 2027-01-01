import pytest
import json
from openhand_rl.candeur_duet import SCORE,Duet,plan
from openhand_rl.candeur_reference import MARKS,plane,fit
from openhand_rl.semantic_views import Calibration


def rows(age=20):
    return [[t,t+age,z,.6] for t,z in zip([1220,1240,1260],[7.,6.,5.])]


def test_optical_projection_accounts_for_age():
    a,b = fit(rows(),5.),fit(rows(40),5.)
    assert a.velocity==pytest.approx(-.05)
    assert a.predicted==pytest.approx(2.75)
    assert b.predicted==pytest.approx(a.predicted)
    assert abs(b.trim)<abs(a.trim)
    assert fit(rows(46),5.) is None
    assert fit(rows()[:2],5.) is None
    assert fit(rows()[::-1],5.) is None
    seq = rows()
    seq[1][2] = 12.
    assert fit(seq,5.) is None


def test_reference_needs_distinct_unoccluded_views():
    root = SCORE.parent.parent/"artifacts"/"reduced18"/"eye-in"
    row = json.loads(next(root.glob("*.json")).read_text())["rows"][0]
    cal = tuple(Calibration(**c) for c in row["config"]["semantic"]["calibration"])
    marks = [c.project(x)[0].tolist() for c in cal for x in MARKS]
    assert plane(cal,marks)[0]==pytest.approx(40.)
    assert plane(cal,[None]*6+marks[6:]) is None
    assert plane(cal,[x if i%3==0 else None for i,x in enumerate(marks)]) is None
    marks[1][0] += 5
    assert plane(cal,marks) is None


def test_reference_frame_must_match_finger_frame():
    from types import SimpleNamespace
    spec = dict(policy="duet",segment="chord",shape="ref2")
    ctrl = Duet(plan(spec),None,spec)
    p = SimpleNamespace(views=[SimpleNamespace(capture_ms=1220)])
    assert not ctrl.reference.observe(p,{},None,(1200,[]))
    ctrl.visual.last = ctrl.visual.stamp = 1300
    ctrl.ready.update([0,1])
    ctrl.command(1305)
    assert ctrl.visual.fault=="missing_survey"


def test_original_two_exposure_heuristic_is_disabled():
    spec = dict(policy="duet",segment="chord",shape="ref3")
    ctrl = Duet(plan(spec),None,spec)
    ctrl.ready.update([0,1])
    ctrl.reference.estimates[0] = dict(trim=0.)
    ctrl.visual.last = ctrl.visual.stamp = 1340
    first = ctrl.command(1340)
    assert ctrl.motion is None
    assert 0<first[0]<.675


def test_held_passage_and_optical_deadlines_are_absolute():
    from openhand_rl.candeur_bridge import plan as combined,Bridge
    spec = dict(segment="complete",shape="guide1",policy="duet",start=1,centered=True)
    task = combined(spec)
    assert len(task)==142
    assert task[122].on==pytest.approx(115.75)
    assert task[130].on==task[131].on==pytest.approx(122.95)
    assert task[132].on==pytest.approx(130.15)
    assert task[-1].on+task[-1].hold==pytest.approx(144.55)
    assert [x.hold for x in task[122:]]==([.9]*8+[7.2]*2)*2
    ctrl = Bridge(task,None,spec)
    assert ctrl.right.reference.deadlines[10]==130105
    assert ctrl.left.visual is ctrl.right.visual


def test_wide_uncertainty_or_nonfinite_fails():
    seq = rows()
    seq[-1][-1] = 4.
    assert fit(seq,5.) is None
    seq[-1][-1] = float("nan")
    assert fit(seq,5.) is None
