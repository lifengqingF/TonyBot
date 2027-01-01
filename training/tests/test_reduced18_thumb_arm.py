import json
from pathlib import Path
import numpy as np
from openhand_rl.reduced18 import MOTORS
from openhand_rl.reduced18_thumb_arm import Coordinator,attach,Recovery
from openhand_rl.reduced18_thumb_bench import bench
from openhand_rl.reduced18_train import digest


def test_attached_chain():
    p,_ = bench(20291900,attach)
    m = p.model
    assert m.nu==10 and m.ntendon==20 and not m.actuator_biasprm.any()
    assert [m.joint(i).name for i in m.actuator_trnid[:,0]]==MOTORS[8:]
    assert list(m.jnt_qposadr[-22:-10])==list(range(m.nq-22,m.nq-10))
    body = int(m.geom_bodyid[m.geom("pad").id])
    ancestors = []
    while body:
        ancestors.append(body)
        body = int(m.body_parentid[body])
    assert m.site_bodyid[m.site("wrist_B").id] in ancestors


def test_timed_support_and_latched_abort():
    ctrl = Coordinator([.35,.64,1.663,1.84])
    image = np.zeros((120,360,3))
    image[50:60,180:190,1] = 200
    for i in range(1801):
        if i and i%20==0:
            ctrl.observe(i*.001,image)
        v = ctrl.command(i*.001)
    assert v.shape==(10,) and v[1]>.3 and v[4]<-.4
    assert np.allclose(ctrl.command(1.831),v)
    end = ctrl.command(1.88)
    assert ctrl.abort=="stale" and np.allclose(end[[1,2,4,6,8]],[-.012,-.145,0,0,0])
    assert np.allclose(end[[0,3,9]],v[[0,3,9]])


def test_late_camera_and_loss_records():
    base = Path(__file__).resolve().parents[1]
    rows = json.loads((base/"artifacts/reduced18/thumb-recovery.json").read_text())["rows"]
    assert len(rows)==8 and all("stale" in r["faults"] and r["drive"]["slack_steps"]==0 for r in rows)
    data = json.loads((base/"artifacts/reduced18/thumb-arm-test.json").read_text())
    assert data["sources"]["reduced18_thumb_arm.py"]==digest(base/"openhand_rl/reduced18_thumb_arm.py")
    assert len(data["rows"])==20
    for row in data["rows"]:
        if row["passed"]:
            assert row["drift_mm"]<=5 and row["direction_deg"]<=5
            assert not row["drive"]["slack_steps"] and len(row["events"])==2
