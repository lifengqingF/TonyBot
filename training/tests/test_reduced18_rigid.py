"""Real recorded rejection and geometric rejection tests."""
import json
import numpy as np
import pytest
from openhand_rl.candeur_reference import FRAME,MARKS,plane
from openhand_rl.semantic_views import Calibration
from openhand_rl.candeur_duet import SCORE,Duet,plan


@pytest.fixture(scope="module")
def prior():
    parent = SCORE.parent.parent/"artifacts"/"reduced18"/"eye-complete"
    cfg = json.loads(next(parent.glob("*.json")).read_text())["rows"][0]["config"]
    return tuple(Calibration(**c) for c in cfg["semantic"]["calibration"]),cfg["rail_vision"]["frames"]


def test_recorded_fault_remains_rejected(prior):
    cals,frames = prior
    assert plane(cals,frames["117420"]) is not None
    assert plane(cals,frames["130020"]) is None
    assert plane(cals,frames["130020"],True) is None
    # Reproduce each pair's height independently.
    marks = frames["130020"]
    heights = []
    for j in range(len(MARKS)):
        vectors = np.array([cals[k].ray(marks[3*k+j]) for k in range(2)])
        mats = np.eye(3)-vectors[:,:,None]*vectors[:,None,:]
        point = np.linalg.solve(mats.sum(0),sum(M@c.origin_m for M,c in zip(mats,cals)))
        heights.append(point[2]*1000)
    assert np.ptp(heights)==pytest.approx(1.76672,abs=.0001)


def projected(cals,targets):
    return [c.project(p)[0].tolist() if k<2 else None for k,c in enumerate(cals) for p in targets]


def test_frame_geometry_and_occlusion(prior):
    cals,_ = prior
    assert np.all((FRAME[:,1]*1000-5.5>=-36)&(FRAME[:,1]*1000+5.5<=-6))
    obs = projected(cals,FRAME)
    assert plane(cals,obs,True)[0]==pytest.approx(40)
    def mask(ids):
        return [None if j%8 in ids else uv for j,uv in enumerate(obs)]
    assert plane(cals,mask({0,3,4,7}),True)
    assert plane(cals,mask({0,1,2,3}),True) is None
    assert plane(cals,mask({1,3,5,7}),True) is None
    assert plane(cals,mask({0,1,2}),True) is None
    shifted = FRAME.copy()
    shifted[0,0] -= .001
    shifted[-1,0] += .001
    assert plane(cals,projected(cals,shifted),True) is None
    shifted = FRAME.copy()
    shifted[0,2] -= .0009
    shifted[-1,2] += .0009
    assert plane(cals,projected(cals,shifted),True) is None


def test_aborted_lift_latched():
    spec = dict(policy="duet",shape="relay",segment="phrase")
    ctrl = Duet(plan(spec),None,spec)
    ctrl.visual.fault = "survey"
    ctrl.command(15660)
    assert ctrl.command(15736)[10]==pytest.approx(-.205)
    assert ctrl.command(16000)[10]==pytest.approx(-.205)
    assert ctrl.abort==pytest.approx(15.660)


def test_high_resolution_and_visibility(prior):
    from openhand_rl.rail_audit import trial
    cals,_ = prior
    records = trial(cals,True,5,20313200,2)
    for row in records:
        for residual in row["errors"].values():
            assert residual is not None and abs(residual)<.5
    spec = dict(policy="duet",shape="fine",segment="phrase")
    ctrl = Duet(plan(spec),None,spec)
    assert ctrl.reference.scale==2 and ctrl.reference.frame
    assert ctrl.frame_gains[:2]==(.030,.025)
