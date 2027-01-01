"""Replay one rejected RGB observation and preserve the raw sensor frames."""
import argparse
import json
from pathlib import Path
import numpy as np
from . import reduced18_margin as runner
from .reduced18_tolerance import EXTRA
from .reduced18_sight import detect


def replay(out):
    samples = {}
    def record(rgb,stamp):
        if 3620<=stamp<=3700:
            samples[stamp] = rgb.copy()
        return detect(rgb,stamp)

    out.mkdir(exist_ok=False)
    original = runner.detect
    try:
        runner.detect = record
        result = runner.trial(20304002,"scale",1000,42,.675,profile="capture",
                              fixture=EXTRA["stackHi"],delay=20)
    finally:
        runner.detect = original
    prior = json.loads((Path(__file__).resolve().parents[1]/
        "artifacts/reduced18/capture-fresh20/stackHi/02-scale.json").read_text())["rows"][0]
    if json.loads(json.dumps(result))!=prior:
        raise ValueError("replay differs from archived case")
    details = []
    for stamp,rgb in samples.items():
        r,g,b = rgb.astype(np.int16).transpose(2,0,1)
        y,x = np.where((g>r+45)&(b>r+45)&(abs(g-b)<40))
        details.append(dict(capture_ms=stamp,cyan_pixels=len(x),
            span_xy=[int(np.ptp(x)),int(np.ptp(y))] if len(x) else None,
            detected=[s.name for s in detect(rgb,stamp)]))
        (out/f"{stamp}.ppm").write_bytes(b"P6\n320 160\n255\n"+rgb.tobytes())
    (out/"counts.json").write_text(json.dumps(details,indent=2))
    print(details)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    replay(parser.parse_args().output)
