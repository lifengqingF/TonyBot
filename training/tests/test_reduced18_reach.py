import json
from pathlib import Path
import numpy as np
from openhand_rl.reduced18_reach import assembly, spatial_target, reach
from openhand_rl.reduced18 import MOTORS


def test_only_budgeted_rotor_drives():
    for kind, names in [("thumb",MOTORS[8:11]),("arm",MOTORS[11:])]:
        model,_,_ = assembly(kind)
        assert model.nu==len(names) and model.ntendon==2*model.nu
        assert [model.joint(i).name for i in model.actuator_trnid[:,0]]==names
        assert not model.actuator_biasprm.any()


def test_dynamic_thumb_and_arm():
    thumb = reach("thumb",[-.6,.575,.025],[.047,.05,-.03])
    assert thumb["passed"] and thumb["error_mm"] < 1
    arm = reach("arm",[.1,.12,.08,-.24,.2,-.48,.1],spatial_target())
    assert "slack" in arm["faults"] and 5 < arm["error_mm"] < 20
    assert arm["drive"]["Nm"]<=.045


def test_retained_reach_failures():
    root = Path(__file__).resolve().parents[1]/"artifacts/reduced18"
    for kind,n in [("thumb",4),("arm",13)]:
        rows = json.loads((root/f"{kind}-dyn-v2.json").read_text())["rows"]
        assert len(rows)==n and any(not a["passed"] for a in rows)
        assert all(np.isfinite(a["error_mm"]) for a in rows)


def test_slow_arm_and_solver_gate():
    root = Path(__file__).resolve().parents[1]/"artifacts/reduced18"
    rows = json.loads((root/"arm-slow-v5.json").read_text())["rows"]
    assert len(rows)==13 and sum(r["passed"] for r in rows)==5
    assert all(r["passed"]==(r["balance"]==.95) for r in rows)
    assert any("physics" in r["faults"] for r in rows)
    assert all(not any(r["warnings"]) for r in rows if r["passed"])
    fresh = reach("arm",[.1,.12,.08,-.24,.2,-.48,.1],spatial_target(),slow=True)
    assert fresh["passed"] and fresh["error_mm"] < 1
