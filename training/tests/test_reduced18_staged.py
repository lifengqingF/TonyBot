from types import SimpleNamespace as NS
import numpy as np
from openhand_rl.staged_probe import ShortReturn
from openhand_rl.staged_signature import estimate
from openhand_rl.key_sequence import Chain


def test_latch_and_no_audio_inference():
    p = NS(params=NS(press_mm=7.5,release_mm=3),_pressed={74:False},
           data=NS(time=0.),depth_m=lambda key:p.mm*.001,mm=0.,events=[])
    c = Chain(p)
    for i,(mm,pressed) in enumerate([(7,False),(8,True),(6,True),(3,False)],1):
        p.mm,p._pressed[74],p.data.time = mm,pressed,i*.0005
        c.sample(p)
    r = c.report(p)
    assert [v["interpolated"] for v in r["physical"]]==[.75,2.]
    assert r["final_latch_clear"] and not r["registered"] and r["audio_output_ms"] is None


def test_latched_optical_trip_and_finite_retraction():
    c = ShortReturn(None)
    c.amps = .39
    c.pending.append((7208,(7200,None),.39))
    c.deliver(7208)
    assert c.trip==7208
    assert np.isclose(c.current(7208,True),.385)
    for t in range(7209,7400):
        c.current(t,True)
    assert c.amps==-.05


def test_short_return_needs_optical_evidence():
    c = ShortReturn(None)
    c.amps = .39
    c.rows = [[0,0,0,.31]]*5
    assert np.isclose(c.current(7215,True),.39)
    assert np.isclose(c.current(7216,True),.386)
    c.rows = []
    assert np.isclose(c.current(7217,True),.382)


def test_guard_interval_and_bad_samples():
    c = ShortReturn(None)
    amps = [[i/2,0,c.current(i//2,True) if not i%2 else c.amps] for i in range(12800,15801)]
    rows = [[t,t+8,0,.25 if 7170<=t<=7300 else 0.,True] for t in range(6300,8001,4)]
    trace = dict(rows=rows,current=amps,trip=None)
    assert estimate(trace)["response"]=="abstain"
    assert estimate(dict(trace,trip=7208)) is None
    assert estimate(dict(trace,current=amps[1:])) is None
    rows[0][1] += 1
    assert estimate(trace) is None
