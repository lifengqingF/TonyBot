import json
from pathlib import Path
import numpy as np
from openhand_rl.reduced18_visual_policy import VisualPolicy
from openhand_rl.reduced18_visual import trial, Drive
from openhand_rl.reduced18_train import digest


def test_image_controls_direction_and_loss_zeroes_current():
    policy = VisualPolicy(.34,.17,.355)
    frame = np.zeros((120,160,3),dtype=np.uint8)
    assert not policy.command(.25).any()
    frame[40:50,20:30,1] = 200
    policy.observe(frame)
    left = policy.command(.25)
    policy.observe(frame[:,::-1])
    assert 0 < policy.command(.25)[1] < left[1]
    policy.observe(frame*0)
    assert not policy.command(.25).any()


def test_no_encoder_or_tension_feedback(monkeypatch):
    def forbidden(*args):
        raise AssertionError("legacy observation")
    monkeypatch.setattr(Drive,"sensors",forbidden)
    # Remove image information. There must be no successful controlled strike.
    monkeypatch.setattr("openhand_rl.reduced18_visual_policy.locate",lambda rgb:None)
    result = trial(20290700,[.34,.17,.355])
    assert "lost_marker" in result["faults"] and result["drive"]["amps"]==0


def test_frozen_visual_reports():
    root = Path(__file__).resolve().parents[1]
    seen = set()
    for stage,count in [("pilot",2),("dev",5),("test",20)]:
        report = json.loads((root/f"artifacts/reduced18/vision-{stage}.json").read_text())
        assert len(report["rows"])==count
        for filename in ["reduced18_visual.py","reduced18_visual_policy.py"]:
            assert report["sources"][filename]==digest(root/"openhand_rl"/filename)
        for row in report["rows"]:
            seed = row["config"]["seed"]
            assert seed not in seen
            seen.add(seed)
            if stage!="pilot":
                assert row["policy"]==[.34,.17,.355] and row["passed"]
                assert len(row["track"])==34
