import numpy as np
from openhand_rl.reduced18_group_trip import Interlock,score


def test_no_trip_is_transparent():
    request = np.linspace(-.4,.4,18)
    for name in ("group","partial","slow","lost","single","lift"):
        s = Interlock(name)
        assert s.command(1000,None,1,request,None) is request
        assert s.apply is None


def test_latency_latch_and_bounded_slew():
    prior = np.full(18,.35)
    request = -prior
    s = Interlock("group")
    assert s.command(1000,125,11,request,prior) is request
    assert (s.notify,s.apply)==(625,2000)
    wave = np.array([s.command(t,125,11,request,prior) for t in range(2000,80000,1000)])
    assert np.all(wave[:,10]==0.)
    assert np.max(abs(np.diff(wave,axis=0)))<.011
    np.testing.assert_array_equal(wave[-1],wave[-2])
    assert wave[-1,12]==0 and wave[-1,1]==.35 and np.all(prior==.35)


def test_missed_and_partial():
    a = np.full(18,.25)
    assert Interlock("lost").command(80000,125,1,a,-a) is a
    s = Interlock("partial")
    out = s.command(2000,125,1,a,-a)
    np.testing.assert_array_equal(out[11:],a[11:])
    assert out[0]==0 and out[1]==-.25


def test_contact_and_post_detection_note_disqualify_before_notification():
    row = dict(config=dict(inner=dict(trip_us=125),interlock=dict(notify_us=625,apply_us=2000)),
               contacts=[[0,2,"pad","key"]],events=[],late_contacts=[],
               faults=["encoder_trip","sequence"],passed=False,sustained=False)
    assert score(row)["contained"]
    row["events"].append(dict(midi=65,time_s=.0005,type="key_on"))
    assert not score(row)["contained"] and not score(row)["after_notify"]
    row["events"].clear()
    row["contacts"].append([5,8,"pad","key"])
    assert score(row)["repeat_prior"]==1 and not score(row)["contained"]
    row["contacts"].pop()
    row["faults"].append("drive")
    assert not score(row)["contained"]
