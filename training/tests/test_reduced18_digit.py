import json
from pathlib import Path
import mujoco
import numpy as np
from openhand_rl.reduced18_digit import bench, trial
from openhand_rl.reduced18_drive import Drive
from openhand_rl.reduced18_train import digest, sources

BASE = Path(__file__).resolve().parents[1]/"artifacts/reduced18"


def test_only_rotors_and_unilateral_passive_force():
    p,_ = bench(20290100)
    m,d = p.model,p.data
    drive = Drive(m,d)
    assert (m.nu,m.ntendon)==(2,4)
    assert [m.joint(i).name for i in drive.ids]==["index_flex","index_spread"]
    assert not m.actuator_biasprm.any()
    for theta in [-1.,1.]:
        d.qpos[drive.q[0]] = theta
        mujoco.mj_forward(m,d)
        pull,ret,*side = drive.tensions()
        assert min(pull,ret)==0 and max(pull,ret)>9
        assert np.allclose(side,1.5)
        assert np.isclose(d.qfrc_passive[drive.v[0]],-.005*(pull-ret))
        for i,r in enumerate([.015,.0075,.003]):
            assert np.isclose(d.joint(f"bend{i}").qfrc_passive[0],r*(pull-ret))
    d.qvel[drive.v] = [180,-180]
    drive.apply(np.array([1.,-1.]))
    assert np.allclose(d.ctrl,[.24,-.24])


def test_real_press_and_negative_control():
    hit = trial(20290400,[.7,.172,.3795])
    assert hit["passed"] and hit["peak_N"]>0 and hit["depth_mm"]>=7.5
    miss = trial(20290400,[0.,.172,.3795])
    assert not miss["events"] and "sequence" in miss["faults"]


def test_frozen_policy_and_split():
    seen = set()
    for stage in ("tune","dev","test"):
        a = json.loads((BASE/f"{stage}-v1.json").read_text())
        assert a["sources"]==sources()
        seeds = {r["config"]["seed"] for r in a["rows"]}
        assert not seen.intersection(seeds)
        seen.update(seeds)
        if stage=="tune":
            assert a["passed"]<len(a["rows"])
            policy = a["policy"]
        else:
            assert a["tuning_sha256"]==digest(BASE/"tune-v1.json")
            assert all(r["policy"]==policy for r in a["rows"])
