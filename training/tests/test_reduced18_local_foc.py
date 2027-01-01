"""Local drive boundary. All angle and current data remain within the drive."""
from types import SimpleNamespace
import numpy as np
import pytest
from openhand_rl.reduced18_local_foc import LocalFOC,quantized,PROFILES


def fake():
    return SimpleNamespace(q=slice(None),v=slice(None),axis_caps=np.full(18,.5),
                           temp=np.full(18,25.),d=SimpleNamespace(
                               qpos=np.zeros(18),qvel=np.zeros(18),ctrl=np.full(18,.4)))


def test_quantization_and_wrap():
    tick = 2*np.pi/16384
    np.testing.assert_allclose(quantized(np.array([0.,-.2*tick,2*np.pi,1.1*tick]),14),
                               [0.,0.,0.,tick],atol=1e-12)


def test_four_slot_age_and_inner_tracking():
    loop = LocalFOC("aligned",3)
    drive = fake()
    ages,err = loop.frame(0,drive.d.qpos,drive.d.qvel)
    assert np.all(abs(ages[:,:4]-[29,23,17,11])<=2.)
    np.testing.assert_allclose(err,0.,atol=1e-12)
    start = loop.apply(0,drive)
    assert np.all((start>0)&(start<.4))
    for i in range(1,6):
        end = loop.apply(i,drive)
    np.testing.assert_allclose(end,.4,atol=1e-7)
    assert not loop.bad


def test_mechanical_error_multiplied_by_pole_pairs():
    loop = LocalFOC("aligned",5)
    loop.offset[:] = np.deg2rad(1.)
    _,err = loop.frame(0,np.zeros(18),np.zeros(18))
    np.testing.assert_allclose(np.rad2deg(err),7.,atol=1e-10)


@pytest.mark.parametrize("profile",["crc1","crc8","missing","stale","thumb"])
def test_hold_crc_then_latch(profile):
    loop = LocalFOC(profile,6)
    motor = PROFILES[profile].motor-1
    i = PROFILES[profile].start_ms*2
    drive = fake()
    for step in range(i-4,i+5):
        last = loop.apply(step,drive)
    assert loop.rejected==PROFILES[profile].bad_frames
    if profile=="crc1":
        assert loop.trip_us is None and last[motor]>.38
    else:
        assert loop.trip_us==i*500+125
        assert loop.bad=={"encoder_trip"}
        assert abs(last[motor])<1e-6
        assert np.all(np.delete(last,motor)>.38)
    assert loop.maxima[2].max()<=.5


def test_age_delay_reduces_transverse_torque_at_speed():
    drive = fake()
    drive.d.qvel[:] = 40.
    loop = LocalFOC("aged",15)
    loop.phase[:] = 0
    loop.offset[:] = 0
    loop.previous[:] = -.02
    loop.prev2[:] = -.04
    age,err = loop.frame(1000,drive.d.qpos,drive.d.qvel)
    assert age.min()>500 and age.max()<540
    assert np.all(np.cos(err)<.995)
    assert not loop.bad


def test_thermal_and_voltage_checks_can_fail():
    drive = fake()
    drive.d.qvel[:] = 210.
    drive.axis_caps[:] = .2
    loop = LocalFOC("ssi",0)
    loop.apply(0,drive)
    assert {"foc_current","foc_voltage"}<=loop.bad

def test_decoder_flags_and_local_clock():
    from openhand_rl.reduced18_local_foc import decode
    prior = (.2,80.)
    for stamp in [79.,80.,101.,np.nan]:
        assert decode(100.,.3,stamp,prior)==(.2,80.,True)
    for flags in [dict(present=False),dict(crc_ok=False)]:
        assert decode(100.,.3,90.,prior,**flags)==(.2,80.,True)
    assert decode(100.,.2,90.,prior)==(.2,90.,False)
