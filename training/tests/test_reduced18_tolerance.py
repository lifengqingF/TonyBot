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
