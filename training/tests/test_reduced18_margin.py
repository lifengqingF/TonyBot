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


def test_fast_sector_clock_and_yaw_reserve():
    policy = SectorPolicy("scale",1000,42)
    assert [round(c.on*1000) for c in policy.task]==list(range(550,7551,1000))
    assert [c.midi for c in policy.task]==[60,62,64,65,67,69,71,72]
    assert max(abs(policy.prepare(t/1000)[11]) for t in range(8250))==pytest.approx((.6955+.115)*25/42)


def test_derating_trace_includes_clipped_interval():
    p,_ = bench(20298901,25,.675)
    drive = LimitedDrive(p.model,p.data,25,.675)
    request = np.zeros(18)
    request[11] = -.73
    drive.apply(request)
    drive.apply(np.zeros(18))
    log = drive.summary()
    assert log["trace"][0][:5]==[0,-.73,-.675,0.,0.]
    assert log["near_limit_s"]==[[0.,.0005]]
    assert log["limited_steps"]==1
