"""Synthetic unit checks only. No hardware observations."""
import pytest
from openhand_rl.tension_survey import survey


def readings():
    for cycle in range(1,4):
        for direction in ("up","down"):
            for turns in (-.25,0.,.25):
                common = 4.8+turns*.75*1.2+.01*cycle+.02*(direction=="down")
                yield dict(run="test",cycle=str(cycle),turns=str(turns),direction=direction,
                           pull_N=str(common+.05),return_N=str(common-.05))


def test_measured_slope_and_reversal():
    measured = survey(readings())
    assert measured["quarter_turn_N"]==pytest.approx(.225)
    assert measured["max_direction_difference_N"]==pytest.approx(.02)
    for r in measured["settings"]:
        assert r["imbalance_N"]==pytest.approx(.1)
        assert r["repeat_sd_N"]==pytest.approx(.01)


@pytest.mark.parametrize("issue",["missing","repeat","nan","travel","mix"])
def test_invalid_survey(issue):
    rows = list(readings())
    if issue=="missing":
        rows.pop()
    elif issue=="repeat":
        rows.append(rows[0])
    elif issue=="nan":
        rows[0]["pull_N"] = "nan"
    elif issue=="travel":
        rows[0]["turns"] = "4"
    else:
        rows[0]["run"] = "other"
    with pytest.raises(ValueError):
        survey(rows)
