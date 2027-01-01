import numpy as np
import pytest
from openhand_rl.reduced18_margin_model import bench
from openhand_rl.reduced18_sector_balance import passive
from openhand_rl.reduced18_tolerance import CASES


@pytest.mark.parametrize("case",list(CASES))
def test_physical_profiles(case):
    spec = CASES[case]
    a,_ = bench(20300003,42,.675,support=passive)
    b,_ = bench(20300003,42,.675,support=spec.mount)
    m,n = a.model,b.model
    assert (n.nu,n.ntendon)==(18,44)
    assert not n.body_gravcomp.any()
    assert np.allclose(n.actuator_ctrlrange,m.actuator_ctrlrange)
    assert np.allclose(n.tendon_stiffness[:36],m.tendon_stiffness[:36])
    assert np.allclose(n.tendon_lengthspring,m.tendon_lengthspring)
    assert np.allclose(n.tendon_stiffness[36:],spec.rate*m.tendon_stiffness[36:])
    assert np.allclose(n.tendon_frictionloss[36:],spec.friction_N)
    assert np.allclose(n.tendon_damping[36:],spec.damping_Ns_m)
    assert not n.tendon_frictionloss[:36].any()
    assert not n.tendon_damping[:36].any()
    assert np.allclose(n.wrap_prm[n.tendon_adr[36]:],spec.radius*m.wrap_prm[m.tendon_adr[36]:])
    assert n.wrap_prm[n.tendon_adr[22]+1]==pytest.approx(-.042*spec.yaw)
    assert n.wrap_prm[n.tendon_adr[23]+1]==pytest.approx(.042*spec.yaw)
    for joint in ("pitch","elbow_hinge","wrist"):
        i = m.joint(joint).qposadr[0]
        assert n.qpos_spring[i]==pytest.approx(spec.bias*m.qpos_spring[i])


def test_spread_gestures_are_local_and_keep_the_task_clock():
    from openhand_rl.reduced18_spread import SpreadPolicy
    from openhand_rl.reduced18_clearance import ClearancePolicy
    old,new = [cls("scale",1000,42) for cls in (ClearancePolicy,SpreadPolicy)]
    assert old.task==new.task
    for u,i,change in [(1.,8,.010),(2.,1,-.021),(2.65,5,.006)]:
        t = old.e+u
        delta = new.prepare(t)-old.prepare(t)
        assert delta[i]==pytest.approx(change)
        assert not np.delete(delta,i).any()


def test_tolerance_report_rejects_unpaired_seeds(tmp_path):
    from openhand_rl.tolerance_report import audit
    import json
    for seed,name in enumerate(("reference","heavy")):
        folder = tmp_path/name
        folder.mkdir()
        c = dict(seed=seed,offset=0,gap=.0045,stiffness=1400,down=50,fixture={},
                 branches=44,profile="spread",cap_A=.675,yaw_mm=42)
        d = dict(sources={},fault=None,rows=[dict(config=c,beat_ms=1000)])
        (folder/"trial.json").write_text(json.dumps(d))
    with pytest.raises(ValueError,match="unmatched"):
        audit(tmp_path)
