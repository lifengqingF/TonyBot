import numpy as np
import pytest
import mujoco as mj
from openhand_rl.reduced18 import MOTORS
from openhand_rl.reduced18_full import DIGITS,bench,camera
from openhand_rl.reduced18_cross import corrupt
from openhand_rl.reduced18_sight import Spot,Tracker,detect
from openhand_rl.reduced18_sequence import Policy


def test_assembly_and_rendered_marker_ids():
    p,_ = bench(20292900)
    m,d = p.model,p.data
    assert (m.nu,m.ntendon,m.neq)==(18,36,2)
    assert [m.joint(i).name for i in m.actuator_trnid[:,0]]==MOTORS
    assert not m.actuator_biasprm.any() and not d.ncon and not m.nmocap
    for name in DIGITS:
        a = m.geom(name+"_pad").id
        for peer in DIGITS:
            b = m.geom(peer+"_pad").id
            assert bool(m.geom_contype[a]&m.geom_conaffinity[b])==(name!=peer)
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    cam = camera(m)
    with mj.Renderer(m,height=160,width=320) as r:
        r.update_scene(d,camera=cam,scene_option=opt)
        spots = detect(r.render(),0)
    assert tuple(s.name for s in spots)==DIGITS


@pytest.mark.parametrize("fault",["mixed","order","overlap"])
def test_bad_batch_inhibits_later_strokes(fault):
    ctrl = Policy("cross",[.45,.13,.057])
    for ms in range(20,2600,20):
        spots = tuple(Spot(n,ms-20,i*25.,0.) for i,n in enumerate(DIGITS))
        ctrl.observe(ms,corrupt(spots,fault) if ms==2100 else spots)
        amps = ctrl.command(ms)
    assert ctrl.visual.fault==fault and not ctrl.ready
    assert np.allclose(amps[9:11],[-.012,-.145])


def test_missing_identity_and_timeout():
    t = Tracker()
    t.accept(20,tuple(Spot("index",0,i*25.,0.) for i in range(5)))
    assert t.fault=="identity"
    t = Tracker()
    t.tick(81)
    assert t.fault=="stale"


def test_cushion_passive_and_motor_budget():
    p,_ = bench(20292901)
    m = p.model
    for n in DIGITS:
        j = m.joint(n+"_compression").id
        assert m.jnt_type[j]==mj.mjtJoint.mjJNT_SLIDE
        assert m.jnt_stiffness[j]==800 and j not in m.actuator_trnid[:,0]
    assert m.nu==18 and m.ntendon==36


def test_frozen_full_matrix():
    import json
    from pathlib import Path
    from openhand_rl.reduced18_train import digest
    base = Path(__file__).resolve().parents[1]
    records = sorted((base/"artifacts/reduced18/full-hold").glob("*.json"))
    assert len(records)==15
    for i,path in enumerate(records):
        data = json.loads(path.read_text())
        for name in ("reduced18_full.py","reduced18_sequence.py","reduced18_cross.py",
                     "reduced18_sight.py","reduced18_matrix.py"):
            assert data["sources"][name]==digest(base/"openhand_rl"/name)
        row = data["rows"][0]
        assert row["config"]["seed"]==20292600+i
        assert row["params"]==[.55,.132,.06]
        if data["fault"]:
            assert row["abort"]==2.1 and data["fault"] in row["faults"]
            assert not row["passed"] and row["ready"]==["middle"]
            assert all(e["midi"]==64 for e in row["events"])
        elif row["mode"]=="cross" and row["passed"]:
            assert row["under"] and row["crossing"]["thumb_minus_distal_mm"][2]<-8
            assert row["penetration_mm"]<=1 and row["cushion_mm"]<=3.1
            assert [e["midi"] for e in row["events"]]==[64,64,65,65,67,67]
            assert row["sustained"]==(len(row["contacts"])==3)
            assert row["sustained"] and row["drive"]["slack_steps"]==0
            assert [s[2] for s in row["contacts"]]==["middle_pad","thumb_pad","index_pad"]
            assert row["drive"]["amps"]<=.75 and row["drive"]["Nm"]<=.045
            assert all(len(frame)==5 and all(s[1]==ms-20 for s in frame)
                       for ms,frame in row["frames"])
    cross = [json.loads(path.read_text())["rows"][0] for path in records[7:]]
    assert len(cross)==8 and all(row["passed"] for row in cross)
