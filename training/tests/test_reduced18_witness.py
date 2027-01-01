import pytest
from openhand_rl.reduced18_sight import NAMES,Spot
from openhand_rl.reduced18_nine_screen import Screen
from openhand_rl.reduced18_witness import receive,survey


def image(t):
    return tuple(Spot(name,t,-81.7+20*i,0) for i,name in enumerate(NAMES))


def test_witness_updates_continuity_only_even_in_permission_window():
    policy = Screen("scale",42)
    packet = image(3040)
    assert receive(policy,3080,packet[:-1],packet)
    assert policy.visual.last==3080
    assert not policy.ready and not any(policy.bias.values())
    assert not receive(policy,3100,image(3060),None)
    assert 65 in policy.ready


@pytest.mark.parametrize("fault",["missing","skew","mixed","stale","overlap","primary","old"])
def test_fail_closed(fault):
    p = Screen("scale",42)
    secondary = image(3040)
    primary = secondary[:-1]
    if fault=="missing":
        secondary = secondary[:-1]
    elif fault=="skew":
        secondary = image(3041)
    elif fault=="mixed":
        secondary = secondary[:-1]+image(3041)[-1:]
    elif fault=="overlap":
        secondary = secondary[:-1]+(Spot("thumb",3040,-21,0),)
    elif fault=="primary":
        primary = secondary[1:]
    elif fault=="old":
        p.visual.stamp = 3040
    assert not receive(p,3086 if fault=="stale" else 3080,primary,secondary)
    assert p.visual.fault and not p.ready


def test_reference_plate():
    calibration = survey()
    assert set(calibration)=={"48","63"}
    for fit in calibration.values():
        assert len(fit["centers_px"])==6 and fit["max_fit_px"]<.5


@pytest.mark.parametrize("offset,tilt",[(.5,0),(-.5,0),(0,1),(0,-1)])
def test_installation_checks_real_survey_images(offset,tilt):
    assert set(survey(offset,tilt))=={"48","63"}
    with pytest.raises(ValueError,match="inconsistent keyboard reference"):
        survey(2*offset,2*tilt)


def test_lag_is_measured_and_cannot_grant_raw_permission():
    from openhand_rl.reduced18_install import Lead
    policy = Lead("scale",42)
    original = Screen("scale",42)
    for p in [original,policy]:
        p.observe(2980,image(2940))
    assert policy.lag==1.
    assert policy.prepare(3.05)[8]<original.prepare(3.05)[8]
    assert 65 not in policy.ready
    # Place the thumb off-column in a genuine receipt-time window.
    for p in [original,policy]:
        p.observe(3100,image(3060)[:-1]+(Spot("thumb",3060,10.,20.),))
    assert not policy.visual.fault and 65 not in policy.ready
    assert policy.prepare(3.25)[8]==pytest.approx(original.prepare(3.25)[8])


def test_invalid_lag_frame_cannot_change_motor_trim():
    from openhand_rl.reduced18_install import Lead
    p = Lead("scale",42)
    p.observe(2980,image(2940)[:-1])
    assert p.visual.fault=="identity" and p.lag==0.
