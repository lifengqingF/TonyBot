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


def test_octave_reports():
    import json
    from pathlib import Path
    from openhand_rl.reduced18_train import digest
    from openhand_rl.octave_report import load
    root = Path(__file__).resolve().parents[1]
    source = root/"artifacts/reduced18/octave-v2"
    assert len(load(source))==11
    for i,f in enumerate(sorted(source.glob("*.json"))):
        data = json.loads(f.read_text())
        for name,expected in data["sources"].items():
            path = root/"openhand_rl"/name if name.endswith(".py") else root.parent/"dist"/name
            assert digest(path)==expected
        r = data["rows"][0]
        assert r["config"]["seed"]==20293200+i
        if data["fault"]:
            assert not r["passed"] and data["fault"] in r["faults"]
            assert abs(r["abort"]-6.1)<1e-9 and r["ready"]==[60,62,64]
            assert [e["midi"] for e in r["events"]]==[60,60,62,62,64,64]
        else:
            assert r["sustained"] and r["passed"] and r["under"]
            assert len(r["contacts"])==8 and len(r["events"])==16
            for j,c in enumerate(plan("scale")):
                on,off = r["events"][2*j:2*j+2]
                assert on["midi"]==off["midi"]==c.midi
                assert r["contacts"][j][2]==c.name+"_pad"
                assert max(abs(on["time_s"]-c.on),abs(off["time_s"]-c.on-.16))<=.02000001
                assert abs(off["time_s"]-on["time_s"]-.16)<=.02000001
            assert len(r["arm"])==763 and r["min_gap"][0]>0
            assert r["drive"]["slack_steps"]==0 and r["peak_N"]<=4
