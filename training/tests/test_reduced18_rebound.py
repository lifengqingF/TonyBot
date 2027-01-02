from types import SimpleNamespace as NS
import numpy as np
import pytest
from openhand_rl import candeur_return as r
from openhand_rl.descent_screen import conditions


def build(shape):
    return NS(task=[NS(on=5.,hold=3.6)],fan_shape=shape,ready={0},abort=None,
              feedback={"survey":[(t,t+40,{"little":[45.,52.,39.]})
                                  for t in (5920,5940,5960)]},
              last=np.linspace(-.1,.2,18))


def test_release_correction_temporary_only():
    d = build("ease7")
    for t in (5.9,8.56,8.62,8.74):
        a = np.zeros(18)
        r.modify(d,t,a)
        assert a[6]==pytest.approx(.042 if t==8.62 else 0.)
        assert not np.delete(a,6).any()


def test_lateral_requires_authorized_recent_track():
    d = build("guide8")
    a = np.zeros(18)
    r.modify(d,6.,a)
    assert a[7]==pytest.approx(.00022)
    assert not np.delete(a,7).any()
    a[:] = 0.
    r.modify(d,6.06,a)
    assert not a.any()
    d.ready.clear()
    r.modify(d,6.,a)
    assert not a.any()


@pytest.mark.parametrize("shape",["guard78","brake78","time78"])
def test_brake_is_latched_and_bounded(shape):
    d = build(shape)
    old = d.last.copy()
    commands = np.array([r.withdraw(d,4.92+i*.001) for i in range(220)])
    assert d.abort==4.92
    assert np.array_equal(old,d.last)
    assert np.allclose(commands[0],old)
    assert np.max(abs(np.diff(commands[:,6])))<.04
    assert commands[-1,6]==pytest.approx(-.05)
    assert np.allclose(commands[:,7],old[7])


def test_losses_are_separate_exposures():
    assert {case[-1] for case in conditions("abort")}=={(4880,"little"),(4920,"little")}
    assert len(list(conditions("check")))==8


def test_extra_catchup_limited_to_delayed_approach():
    d = build("time78")
    for receipt,t,expected in [(4900,4.97,0.),(4920,4.91,0.),(4920,4.97,.017),(4920,5.08,0.)]:
        d.feedback["descent"] = [4880,receipt]
        a = np.zeros(18)
        r.modify(d,t,a)
        assert a[6]==pytest.approx(expected)
        assert not np.delete(a,6).any()
