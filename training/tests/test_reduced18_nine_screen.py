from openhand_rl.reduced18_nine_screen import Screen,latency
from openhand_rl.reduced18_sight import Spot,NAMES


def packet(t):
    return tuple(Spot(name,t,25.*i,0.) for i,name in enumerate(NAMES))


def test_schedule_and_ages():
    delays = latency("jitter",20400000,3.25)
    stamps = list(range(0,7550,20))
    ages = [delays(t) for t in stamps]
    assert min(ages)==35 and max(ages)==45
    times = [t+a for t,a in zip(stamps,ages)]
    assert all(10<=b-a<=30 for a,b in zip(times,times[1:]))
    assert latency("press",1,3.25)(3200)==40
    assert latency("press",1,3.25)(3220)==60


def test_age_and_stale_are_separate_latches():
    policy = Screen("scale",42)
    policy.observe(45,packet(0))
    assert policy.visual.last==45
    policy.observe(66,packet(20))
    assert policy.visual.fault=="age"
    policy.observe(85,packet(40))
    assert policy.visual.fault=="age" and policy.visual.last==45
    other = Screen("scale",42)
    other.observe(40,packet(0))
    other.command(70)
    assert not other.visual.fault
    other.command(71)
    assert other.visual.fault=="stale"


def test_abort_audit_rejects_new_strikes_and_late_contact():
    from openhand_rl.nine_audit import clean_abort
    row = dict(abort=1.,passed=False,late_contacts=[],clipped=0,
               faults=["stale","sequence"],events=[],contacts=[])
    assert clean_abort(row)
    assert not clean_abort(dict(row,events=[dict(type="key_on",time_s=1.01)]))
    assert not clean_abort(dict(row,contacts=[[2001,2010,"pad","key"]]))
    assert not clean_abort(dict(row,late_contacts=[{}]))
    assert not clean_abort(dict(row,faults=["age","collision"]))
