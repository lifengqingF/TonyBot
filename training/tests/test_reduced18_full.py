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
