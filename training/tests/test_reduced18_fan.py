from openhand_rl.candeur_duet import Duet,plan
from openhand_rl.candeur_fan import FINGERS
import pytest


def test_substitution():
    task = plan({"segment":"lhAB"})
    assert [c.midi for c in task]==[48,52,55,48,53,57]
    assert [c.name for c in task]==[*FINGERS[1],*FINGERS[2]]
    assert all(c.hold==7.2 for c in task)
    assert task[0].column==pytest.approx(53.47021276596)
    assert task[0].on+task[0].hold==pytest.approx(task[3].on)
    assert task[3].column==task[0].column
    assert [c.midi for c in plan({"segment":"lhCC"})]==[48,48]


def test_missing_approach_aborts():
    spec = dict(policy="duet",segment="lhA",shape="arc1")
    driver = Duet(plan(spec),None,spec)
    driver.visual.tick = lambda ms: None
    driver.ready.update(range(3))
    driver.command(1146)
    assert driver.abort==pytest.approx(1.146)
    assert driver.visual.fault=="missing_pad"


def test_second_rise_only_after_permission():
    import numpy as np
    spec = dict(policy="duet",segment="lhCC",shape="line3")
    driver = Duet(plan(spec),None,spec)
    driver.visual.tick = lambda ms: None
    driver.ready.add(0)
    driver.fan.estimates = {"1350little":[24.,0.],"8550little":[-6.,0.]}
    driver.command(8411)
    assert driver.visual.fault=="unready"
    assert driver.abort==pytest.approx(8.411)
    assert np.isfinite(driver.command(8550)).all()
