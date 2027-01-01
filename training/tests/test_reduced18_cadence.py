"""Bounded approach and explicit front boundary assumptions."""
from types import SimpleNamespace
import xml.etree.ElementTree as ET
import numpy as np
import pytest
from openhand_rl.semantic_touch import Cadence,Touch
from openhand_rl.reduced18_case_boundary import enclose


def fake():
    c = object.__new__(Cadence)
    c.sight = {}
    c.wave = "phase"
    c.ready = set()
    c.visual = SimpleNamespace(fault=None)
    c.task = [SimpleNamespace(midi=67,on=4.15)]
    return c


def test_clock_preserves_beat_release_and_permission():
    c = fake()
    c.sight = {360:(-6.,1.,400),540:(1.,1.,580)}
    assert c.lead_ms(60)==11 and c.lead_ms(67)==20
    assert c.attack_clock(4.05)==4.05
    c.ready.add(67)
    assert c.attack_clock(4.05)==pytest.approx(4.07)
    assert c.attack_clock(4.21)==4.21
    assert np.min(np.diff([c.attack_clock(x) for x in np.arange(3.9,4.35,.001)]))>0


def test_optical_gating_and_capture_timestamp(monkeypatch):
    monkeypatch.setattr(Touch,"observe_packet",lambda self,p:{"thumb":True})
    c = fake()
    assert c.lead_ms(60)==0 and c.lead_ms(62)==0
    for ts,age,confidence,status in [(360,46,1.,"visible"),(360,40,.39,"visible"),
                                    (540,20,1.,"missing"),(380,20,1.,"visible")]:
        f = SimpleNamespace(status=status,confidence=confidence,center_px=(0.,-6.75))
        v = SimpleNamespace(capture_ms=ts,features=[f]*5)
        c.observe_packet(SimpleNamespace(views=[v],receipt_ms=ts+age))
    assert not c.sight
    v.capture_ms=360
    c.observe_packet(SimpleNamespace(views=[v],receipt_ms=400))
    assert c.lead_ms(60)==pytest.approx(3.75)
    assert c.lead_ms(62)==0


def test_rail_is_fixed_collidable_geometry():
    root = ET.fromstring(enclose("<mujoco><worldbody/></mujoco>"))
    rail,bed = root.findall("./worldbody/geom")
    assert rail.get("name")=="front_rail" and bed.get("name")=="key_bed"
    assert rail.get("contype")=="1" and rail.get("conaffinity")=="2"
    assert np.fromstring(rail.get("pos"),sep=" ")[2]+np.fromstring(
        rail.get("size"),sep=" ")[2]==pytest.approx(.035)
    assert not root.findall(".//actuator")

def test_follow_alignment_never_grants_strike(monkeypatch):
    monkeypatch.setattr(Touch,"prepare",lambda self,t:np.zeros(18))
    obj=fake()
    obj.wave="follow"
    obj.abort=None
    obj.sight={3800:(-9.,.8,3840)}
    a=obj.prepare(3.97)
    assert a[1]==pytest.approx(.007) and np.count_nonzero(a)==1
    assert not obj.ready and not obj.prepare(4.16).any()
    obj.abort=3.9
    assert not obj.prepare(3.97).any()
