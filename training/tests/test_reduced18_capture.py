import pytest
from openhand_rl.reduced18_capture import CapturePolicy
from openhand_rl.reduced18_spread import SpreadPolicy
from openhand_rl.reduced18_sight import Spot,NAMES


def image(ts,thumb=2.3):
    return tuple(Spot(name,ts,x,20. if name=="thumb" else 0.) for name,x in zip(NAMES,(-15,14,41,68,thumb)))


def test_capture_gate_preserves_raw_receipt_permission():
    old,new = [cls("scale",1000,42) for cls in (SpreadPolicy,CapturePolicy)]
    for p in (old,new):
        p.observe(3240,image(3200))
    assert old.bias[65]==pytest.approx(.001)
    assert new.bias[65]==0.
    new.observe(3260,image(3220))
    assert new.bias[65]==pytest.approx(.001)
    new.observe(3340,image(3300,7.))
    assert 65 not in new.ready
    new.observe(3380,image(3340))
    assert 65 in new.ready


def test_bad_packet_does_not_correct():
    for spots in ((),image(4060)[:-1]+(Spot("thumb",4040,2.,0.),)):
        p = CapturePolicy("scale",1000,42)
        p.observe(4100,spots)
        assert p.visual.fault and p.shift==0 and not p.ready


def test_alignment_uses_captured_markers_at_both_delays():
    for delay in (20,40):
        p = CapturePolicy("scale",1000,42)
        p.observe(4060+delay,image(4060))
        assert p.shift==pytest.approx(-.8)
        assert not p.ready
        old = SpreadPolicy("scale",1000,42)
        assert p.prepare(4.5)[11]<old.prepare(4.5)[11]
        assert p.prepare(4.5)[1]>old.prepare(4.5)[1]


def test_approach_requires_real_permission_and_preserves_finger_clock():
    from openhand_rl.reduced18_capture import ApproachPolicy
    old,new = [cls("scale",1000,42) for cls in (CapturePolicy,ApproachPolicy)]
    for p in (old,new):
        p.visual.last = 4450
    assert old.task==new.task
    assert new.command(4450)[0]==old.command(4450)[0]
    for p in (old,new):
        p.ready.add(67)
    assert new.command(4450)[0]<old.command(4450)[0]
    for p in (old,new):
        p.visual.last = 4650
    assert new.command(4650)[0]==old.command(4650)[0]


def test_nine_stays_separate_and_uses_raw_permission():
    from openhand_rl.reduced18_nine import Nine
    p = Nine("scale",42)
    assert [round(c.on*1000) for c in p.task]==list(range(550,6851,900))
    p.observe(3060,image(3040,7.))
    assert 65 not in p.ready
    p.observe(3080,image(3060))
    assert 65 in p.ready
    assert list(p.ready)==[65]
