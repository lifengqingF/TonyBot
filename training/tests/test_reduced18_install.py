"""Mechanical invariants for the optional installation experiment."""
import numpy as np
import pytest

from openhand_rl.candeur_install import ARM, Survey
from openhand_rl.reduced18_case_boundary import BOXES, enclose
from openhand_rl.route_screen import fixture
from openhand_rl.semantic_candeur import keyboard


def build(setback):
    route = fixture("stage2", "reference")
    def support(xml):
        return enclose(route.mount(xml))
    return keyboard(20312320,42,.675,support,{} if setback is None else dict(setback_mm=setback))[0]


def test_mount_changes_only_fixed_translation():
    original = build(None)
    moved = build(5)
    m = moved.model
    assert original.model.nu == m.nu == 18
    for field in ("geom_size","geom_contype","geom_conaffinity","body_mass",
                  "body_inertia","body_quat","actuator_ctrlrange","jnt_range"):
        np.testing.assert_array_equal(getattr(original.model,field),getattr(m,field))
    diff = m.body_pos-original.model.body_pos
    assert np.count_nonzero(diff) == 1
    assert diff.sum() == pytest.approx(-.005)
    for name,half in zip(ARM,[.16,.16,.04]):
        g = m.geom(name)
        np.testing.assert_allclose(g.size,[.018,half,0])
        assert g.contype[0]&2
        assert not original.model.geom(g.id).name
        np.testing.assert_allclose(moved.data.geom_xpos[g.id]-original.data.geom_xpos[g.id],
                                   [0,-.005,0],atol=1e-12)
    for key in moved.key_geoms:
        np.testing.assert_array_equal(original.data.geom_xpos[key],moved.data.geom_xpos[key])
    for name,(lo,hi) in BOXES.items():
        np.testing.assert_allclose(m.geom(name).size,(np.subtract(hi,lo)/2000))
        np.testing.assert_allclose(moved.data.geom(name).xpos,np.add(hi,lo)/2000)


def test_corner_distance_matches_capsule_at_neutral():
    p = build(0)
    survey = Survey(p.model,True)
    survey.sample(p.model,p.data,0)
    result = survey.report(p.model)
    assert len(result["gaps_mm_ms"]) == 46
    assert result["tip_mm_ms_xyz"][0] == pytest.approx(
        result["gaps_mm_ms"]["wrist_adapter/front_rail"][0],abs=.001)
    assert result["tip_mm_ms_xyz"][3] == pytest.approx(-48)


@pytest.mark.parametrize("value",[-1,11,float("nan")])
def test_reject_out_of_screen(value):
    with pytest.raises(ValueError,match="setback"):
        build(value)


def test_installation_trace_and_negative_control():
    import json
    from openhand_rl.semantic_candeur import SCORE
    root = SCORE.parent.parent/"artifacts"/"reduced18"
    def row(pattern):
        return json.loads(next(root.glob(pattern)).read_text())["rows"][0]
    stock = row("rt-next/20312320-*.json")
    free = row("fit-open/sb0-*.json")
    assert all(free[k]==stock[k] for k in stock if k!="config")
    assert free["config"]["installation"]["additional_tip_setback_mm_ms"][0] > 1.8
    fixed = row("fit-dev/sb0-*.json")
    assert not fixed["sustained"]
    contacts = [c for c in fixed["contacts"] if "front_rail" in c]
    assert len(contacts)==22
    assert all("wrist_adapter" in c for c in contacts)
    for mm in [3,5,7]:
        r = row(f"fit-dev/sb{mm}-*.json")
        assert r["sustained"] and len(r["events"])==64
        info = r["config"]["installation"]
        assert info["samples"]==58300
        assert len(info["gaps_mm_ms"])==46
        assert min(x[0] for x in info["gaps_mm_ms"].values()) > 0
        assert info["tip_mm_ms_xyz"][0] == pytest.approx(
            info["gaps_mm_ms"]["wrist_adapter/front_rail"][0],abs=.001)
