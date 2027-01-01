import numpy as np
import mujoco as mj
from openhand_rl.reduced18_margin_model import bench
from openhand_rl.reduced18_sector_balance import ARM,passive,fit


def test_coupled_support_reconstructs_neutral_stiffness_without_active_forces():
    p,_ = bench(20300001,42,.675,support=passive)
    m,d = p.model,p.data
    assert (m.nu,m.ntendon,m.nmocap)==(18,44,0)
    assert not m.body_gravcomp.any() and not m.actuator_biasprm.any()
    assert np.allclose(m.actuator_ctrlrange,[-.675,.675])
    joints = [m.joint(j).id for j in ARM]
    assert not set(joints).intersection(m.actuator_trnid[:,0])
    q,v = m.jnt_qposadr[joints],m.jnt_dofadr[joints]
    bias,K = fit()
    assert np.allclose(bias,[0,2.605545704,0,1.432919598,0,.233834,0])
    k = m.jnt_stiffness[joints]
    assert np.allclose(k*m.qpos_spring[q],bias)
    assert np.allclose(m.tendon_stiffness[36::2],[484.963,136.293,199.219,264.510],atol=.001)
    assert np.allclose(-m.tendon_lengthspring[36:,1]*m.tendon_stiffness[36:],2.)
    routes = []
    for x in np.eye(7):
        d.qpos[q] = x
        mj.mj_forward(m,d)
        routes.append(d.ten_length[36:].copy())
        assert not d.qfrc_gravcomp[v].any()
    B = np.array(routes)
    assert np.allclose(B[:,::2],-B[:,1::2])
    assert np.allclose(np.diag(k)+(B*m.tendon_stiffness[36:])@B.T,K,atol=1e-5)


def test_reference_is_still_opt_in_independent():
    piano,_ = bench(20300002,42,.75)
    assert piano.model.ntendon==36
    assert np.isclose(piano.model.body_gravcomp.max(),.95)


def test_local_gestures_require_visual_permission_for_strikes():
    from openhand_rl.reduced18_margin_model import SectorPolicy
    from openhand_rl.reduced18_clearance import ClearancePolicy
    for beat in (1200,1000):
        base,new = [cls("scale",beat,42) for cls in (SectorPolicy,ClearancePolicy)]
        for t in (3.1,3.46,4.14,7.47,7.52):
            delta = new.prepare(t)-base.prepare(t)
            assert not delta[1:].any()
            if beat==1200:
                assert not delta.any()
        if beat==1000:
            assert new.prepare(3.1)[0]<base.prepare(3.1)[0]
            new.ready.update([65,72])
            assert new.prepare(3.46)[9]<base.prepare(3.46)[9]
            assert new.prepare(7.47)[6]<base.prepare(7.47)[6]
            assert new.prepare(7.52)[6]>base.prepare(7.52)[6]
