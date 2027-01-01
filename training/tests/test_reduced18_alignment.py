from types import SimpleNamespace
import numpy as np
import pytest
from openhand_rl.candeur_duet import Duet,plan
from openhand_rl.candeur_fan import RETURN,WATCH


def test_lateral_direction_and_slew():
    spec = dict(policy="duet",segment="lhA",shape="trim8")
    d = Duet(plan(spec),None,spec)
    d.visual.points = {"little":(53,0)}
    for stamp in (1020,1040,1060,1080):
        packet = SimpleNamespace(receipt_ms=stamp+20,views=[SimpleNamespace(capture_ms=stamp)])
        d.fan.observe(d,packet,{"little":np.array([.039,0.,.025])})
    assert [x[-1] for x in d.fan.lateral]==pytest.approx([.004,.008,.012,.012])
    d.fan.observe(d,SimpleNamespace(receipt_ms=1120,views=[SimpleNamespace(capture_ms=1100)]),{})
    assert d.visual.fault=="missing_lateral"


def test_passive_vs_command():
    assert RETURN["gapSlow"]==RETURN["gapHigh"]
    assert WATCH["gapSlow"]==(.1,4.8) and WATCH["gapHigh"]==(.1,5.2)
    assert RETURN["slow"][1]>RETURN["watch"][1]
    assert WATCH["slow"]==WATCH["watch"]


def test_two_voice_clock():
    from openhand_rl.candeur_voices import observe
    spec = dict(policy="duet",segment="voices",shape="voice1")
    task = plan(spec)
    assert [c.midi for c in task]==[79,75,74,72,78,75,74,72]
    assert [c.hold for c in task]==[3.6,.9,.9,.9]*2
    assert task[0].on+task[0].hold==task[4].on
    assert task[1].on-task[0].on==pytest.approx(.9)
    assert task[1].column==pytest.approx((task[2].column+task[3].column)/2+26.95)
    d = Duet(task,None,spec)
    d.ready.add(1)
    d.permissions.append([1])
    packet = SimpleNamespace(receipt_ms=2100,views=[SimpleNamespace(capture_ms=2080)])
    observe(d,packet,{"middle":[0.,.030,.05]})
    assert not d.ready and not d.permissions
