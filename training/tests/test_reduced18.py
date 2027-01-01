import numpy as np
from openhand_rl.reduced18 import MOTORS, P, R, pair, digit, thumb, arm


def test_single_spool_conserves_differential_excursion():
    assert len(MOTORS) == len(set(MOTORS)) == 18
    assert MOTORS[8:11] == ["thumb_opposition","thumb_flex","thumb_abduction"]
    delta = np.array([-10.,-1.,-.2,0.,.2,1.,10.])
    route = .004
    theta, a, b, ok = pair(delta, route)
    np.testing.assert_allclose(a-b, delta, atol=1e-12)
    offset = (R*theta-route)*P["cable_stiffness"]
    np.testing.assert_allclose(a, np.maximum(0., .3+offset))
    np.testing.assert_allclose(b, np.maximum(0., .3-offset))
    assert ok.tolist() == [False,True,True,True,True,True,False]
    assert not pair(0.,.030)[3]


def test_flex_coupling_and_passive_preload():
    assert digit()["feasible"] and digit()["tension_N"][1] == 0
    assert not digit(1.)["feasible"]
    enlarged = digit(1.,1.5)
    preloaded = digit(1.,1.5,3.5)
    assert enlarged["feasible"] and enlarged["tension_N"][1] == 0
    assert min(preloaded["tension_N"]) > 0
    assert np.isclose(enlarged["torque_Nm"],preloaded["torque_Nm"])


def test_thumb_reach_bound():
    rows = thumb()
    assert rows[0]["geometric_lower_bound_mm"] > 10
    assert rows[1]["nearest_mm"] < 1
    assert all(r["nearest_mm"] >= r["geometric_lower_bound_mm"]-1e-8 for r in rows)


def test_arm_balance_and_slack():
    assert not any(x["feasible"] for x in arm(.8))
    assert [x["feasible"] for x in arm(.9)] == [True,True,True,False]
    assert all(x["feasible"] and x["slack_sides"] == 2 for x in arm(.95))
    assert all(x["slack_sides"] == 0 for x in arm(1.))


def test_fixed_preload_is_not_extra_torque():
    from openhand_rl.reduced18_preload import screen
    for fraction, expected in ((.8, 0), (.9, 3), (.95, 4)):
        result = screen(fraction)
        assert result["pass_count"] == expected
        assert np.isclose(result["min_return_N"], .3)
        assert result["max_travel_rad"] < P["spool_limit"]
