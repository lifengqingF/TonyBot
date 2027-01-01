import numpy as np
from openhand_rl.reduced18 import MOTORS
from openhand_rl.reduced18_sight import Spot,NAMES
from openhand_rl.reduced18_octave_policy import Octave,plan
from openhand_rl.reduced18_octave import bench,corrupt


def test_octave_keyboard_and_schedule():
    p,_ = bench(20293900)
    assert p.notes[-1]==72 and abs(p.geometry[64].x_m)<1e-8
    assert (p.model.nu,p.model.ntendon,p.model.nmocap)==(18,36,0)
    assert [p.model.joint(i).name for i in p.model.actuator_trnid[:,0]]==MOTORS
    task = plan("scale")
    assert [c.midi for c in task]==[60,62,64,65,67,69,71,72]
    assert [c.name for c in task]==["thumb","index","middle","thumb","index","middle","ring","little"]
    assert [c.on for c in task]==[.55+2*i for i in range(8)]


def test_repeated_finger_requires_new_permission():
    ctrl = Octave("scale")
    for ms in range(20,6760,20):
        spots = tuple(Spot(n,ms-20,i*20.,0.) for i,n in enumerate(NAMES))
        # Thumb aligned only for C4. F4 is deliberately unreachable.
        spots = spots[:-1]+(Spot("thumb",ms-20,-83.,0.),)
        ctrl.observe(ms,spots)
        cmd = ctrl.command(ms)
        if ms==6600:
            assert cmd[9]<0
    assert 60 in ctrl.ready and 65 not in ctrl.ready


def test_octave_fault_latch():
    for fault in ["mixed","order","overlap"]:
        ctrl = Octave("scale")
        for ms in range(20,14600,20):
            spots = tuple(Spot(n,ms-20,i*20.,0.) for i,n in enumerate(NAMES))
            ctrl.observe(ms,corrupt(spots,fault) if ms==6100 else spots)
            cmd = ctrl.command(ms)
            if ms>6160:
                assert np.allclose(cmd[:8:2],-.05) and cmd[9]<0
        assert ctrl.visual.fault==fault and abs(ctrl.abort-6.1)<1e-9
