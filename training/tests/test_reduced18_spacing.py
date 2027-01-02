import numpy as np
from openhand_rl.reduced18_install import Lead
from openhand_rl.reduced18_spacing import Spacing
from openhand_rl.spacing_trial import plan


def test_only_inactive_spread_changes():
    a,b = [cls("scale",42) for cls in (Lead,Spacing)]
    assert a.task==b.task
    for ms in range(0,7550,5):
        da = b.prepare(ms*.001)-a.prepare(ms*.001)
        assert not np.delete(da,[3,5]).any()
        assert abs(da[3])<=.0180001 and abs(da[5])<=.0110001
        if ms<3265 or ms>4230:
            assert not da.any()


def test_unique_fixed_protocols():
    for batch,n in [("pilot",6),("backup",6),("mount",30),("jitter",12),("stop",30)]:
        jobs = list(plan(batch))
        assert len(set(jobs))==len(jobs)==n
    assert set(j[0] for j in plan("mount")).isdisjoint(j[0] for j in plan("jitter"))


def test_separate_800_clock_and_age_guard():
    from openhand_rl.reduced18_eight import Eight
    from openhand_rl.reduced18_sight import Spot,NAMES
    a = Eight("scale",42)
    assert [round(c.on*1000) for c in a.task]==list(range(550,6151,800))
    assert a.e==2.15
    assert Spacing("scale",42).e==2.35
    for ms in range(0,6850,10):
        a.visual.last = ms
        a.ready.update(c.midi for c in a.task)
        assert np.max(abs(a.command(ms)))<=.675
    a.observe(7000,tuple(Spot(n,6954,20*i,0.) for i,n in enumerate(NAMES)))
    assert a.visual.fault=="age"
