import json
from pathlib import Path
import numpy as np
from openhand_rl.reduced18_thumb_bench import bench
from openhand_rl.reduced18_thumb_policy import Thumb
from openhand_rl.reduced18_train import digest

BASE = Path(__file__).resolve().parents[1]


def test_thumb_motor_ownership():
    p,_ = bench(20291500)
    m = p.model
    assert m.nu==3 and m.ntendon==6 and m.neq==2
    assert not m.actuator_biasprm.any()
    assert [m.joint(i).name for i in m.actuator_trnid[:,0]]==[
        "thumb_opposition","thumb_flex","thumb_abduction"]


def test_abort_latches_and_preserves_last_opposition():
    t = Thumb([.35,.64,.28,.44])
    img = np.zeros((120,200,3))
    img[40:50,105:115,1] = 200
    for n in range(1,21):
        t.observe(n*.02,img)
        last = t.command(n*.02)
    assert last[1]>0 and last[2]>0
    abort = t.command(.431)
    assert np.allclose(abort,[last[0],-.012,-.145])
    t.observe(.44,img)
    assert np.allclose(t.command(.44),abort)
    assert t.abort=="stale"


def test_thumb_reports():
    for stage,count in [("test",20),("loss",6)]:
        data = json.loads((BASE/f"artifacts/reduced18/thumb-{stage}.json").read_text())
        assert len(data["rows"])==count
        for f in ["reduced18_thumb_policy.py","reduced18_thumb_bench.py"]:
            assert digest(BASE/"openhand_rl"/f)==data["sources"][f]
        for r in data["rows"]:
            assert r["policy"]==[.35,.64,.28,.44]
            if stage=="loss":
                assert "stale" in r["faults"] and not r["passed"]
            if r["passed"]:
                assert len(r["events"])==2 and not r["drive"]["slack_steps"]
