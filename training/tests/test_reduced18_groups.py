import json
from pathlib import Path
import numpy as np
import pytest
from openhand_rl.reduced18_groups import GROUPS,HAND,KEYS,COLUMNS,Hand,plan,currents
from openhand_rl.reduced18_group_bench import bench
from openhand_rl.reduced18_train import digest


def frame():
    rgb = np.zeros((120,360,3),dtype=np.uint8)
    for col,color in zip(COLUMNS,[(0,255,0),(255,0,0),(0,0,255),(255,0,255)]):
        i = round(179.5+col)
        rgb[40:48,i-4:i+4] = color
    return rgb


def test_wiring_and_contact_masks():
    assert [i for ids in GROUPS.values() for i in ids]==list(range(1,19))
    p,_ = bench(20291000)
    m = p.model
    assert (m.nu,m.ntendon)==(8,16)
    assert [m.joint(j).name for j in m.actuator_trnid[:,0]]==[
        f"{name}_{axis}" for name in HAND for axis in ("flex","spread")]
    for name in HAND:
        a = m.geom(name+"_pad").id
        for other in HAND:
            b = m.geom(other+"_bone1").id
            assert bool(m.geom_contype[a]&m.geom_conaffinity[b])==(name!=other)


def test_planner_and_pair_routing():
    for beats in [[[60,60]],[[60,62,64]],[[61]],[]]:
        with pytest.raises(ValueError):
            plan(beats)
    hand = Hand(plan([[60,65],[62,64]]))
    for i in range(1,19):
        hand.observe(.02*i,frame())
    amps = currents(.36,hand.intents(.36))
    assert np.allclose(amps[::2],[.34,-.05,-.05,.34])
    assert not currents(.42,hand.intents(.42)).any()
    assert hand.fault=="stale_camera"


def test_visual_interlocks():
    for col,reason in [(None,"lost_marker"),(140,"spacing"),(75,None)]:
        img = frame()
        img[:,:,1] = 0
        if col:
            img[40:48,col:col+8,1] = 255
        h = Hand(plan([[60]]))
        h.observe(.22,img)
        assert h.fault==reason and not h.allowed
        assert currents(.23,h.intents(.23))[0]<=0


def test_reports():
    root = Path(__file__).resolve().parents[1]
    seeds = set()
    for phase,num in [("dev",2),("dev2",4),("test",20)]:
        data = json.loads((root/f"artifacts/reduced18/groups-{phase}.json").read_text())
        assert len(data["rows"])==num
        if phase!="dev":
            for f in ["reduced18_groups.py","reduced18_group_bench.py"]:
                assert data["sources"][f]==digest(root/"openhand_rl"/f)
        for row in data["rows"]:
            seed = row["config"]["seed"]
            assert seed not in seeds
            seeds.add(seed)
            assert sorted(k for beat in row["beats"] for k in beat)==list(KEYS)
            if row["passed"]:
                assert len(row["events"])==8 and row["allowed"]==4
