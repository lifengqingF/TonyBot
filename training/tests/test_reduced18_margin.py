import numpy as np
import pytest
import mujoco as mj
from openhand_rl.reduced18_margin_model import bench,LimitedDrive,SectorPolicy
from openhand_rl.reduced18_tempo_policy import Tempo


@pytest.mark.parametrize("radius",[25,42])
def test_physical_routes_and_cap(radius):
    p,_ = bench(20298900,radius,.675)
    m,d = p.model,p.data
    assert (m.nu,m.ntendon,m.nmocap)==(18,36,0)
    assert np.allclose(m.actuator_ctrlrange,[-.675,.675])
    assert not m.actuator_biasprm.any()
    assert m.joint(m.actuator_trnid[11,0]).name=="shoulder_yaw"
    d.joint("yaw").qpos[0] = .08
    mj.mj_forward(m,d)
    assert np.allclose(d.ten_length[22:24],[-radius*.00008,radius*.00008])
    drive = LimitedDrive(m,d,radius,.675)
    drive.apply(np.ones(18))
    assert np.allclose(d.ctrl,.675) and drive.limited==1


def test_inverse_yaw_feedforward_does_not_change_other_groups():
    old = Tempo("scale",1200)
    new = SectorPolicy("scale",1200,42)
    for ms in range(0,9650,5):
        old.visual.last = new.visual.last = ms
        for c in [old,new]:
            c.ready.update(s.midi for s in c.task)
        a,b = old.command(ms),new.command(ms)
        assert abs(b).max()<=.675
        assert b[11]*42==pytest.approx(a[11]*25)
        assert np.allclose(np.delete(a,11),np.delete(b,11))
