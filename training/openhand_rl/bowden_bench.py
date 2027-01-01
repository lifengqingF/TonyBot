"""Short loaded reversals using only open-loop commands, plus offline routing checks."""
from pathlib import Path
import sys
import json
import numpy as np
from .route_screen import fixture
from .semantic_bowden import HousingTrace
from .semantic_route import Trace
from .reduced18_margin_model import bench,LimitedDrive
from .reduced18_spacing import Spacing
from .reduced18_visual_policy import ramp


def cycle(design,channel):
    cfg = fixture(design,"reference")
    p,_ = bench(20310300,42,.675,support=cfg.mount)
    m,d = p.model,p.data
    drive = LimitedDrive(m,d,42,.675)
    trace = HousingTrace(m,cfg) if getattr(cfg,"extra",0) else Trace(m)
    start = Spacing("scale",42).command(0)
    j = m.joint("wrist_pitch" if channel==16 else "index_flex").qposadr[0]
    link = m.joint("wrist" if channel==16 else "index_bend0").qposadr[0]
    samples = []
    hits = clipped = 0
    for i in range(3600):
        t = (i//2)*.001
        cmd = start.copy()
        cmd[channel] += (.055 if channel==16 else .025)*(
            ramp(t,.35,.22)-2*ramp(t,.65,.44)+ramp(t,1.17,.22))
        drive.apply(cmd)
        clipped += int(np.max(abs(cmd-d.ctrl))>1e-9)
        trace.before(d)
        p.step()
        trace.sample(d)
        hits += int(d.ncon>0)
        if i%2:
            samples.append([i//2+1,float(cmd[channel]),float(5*d.qpos[j]),float(d.qpos[link])])
    return dict(design=design,motor=channel+1,drive=drive.peak,events=p.events,contacts=hits,
                clipped=clipped,rows=samples,trace=trace.finish())


if __name__=="__main__":
    rows = [cycle(x,16) for x in ("ideal","trim","liner","bowden","rough")]
    if len(sys.argv)>2:
        rows.extend(cycle(x,0) for x in ("ideal","pair","pairrough"))
    with Path(sys.argv[1]).open("x") as f:
        json.dump(rows,f,allow_nan=False)
    for r in rows:
        print(r["design"],r["motor"],r["contacts"],r["clipped"],r["drive"]["slack_steps"],
              r["rows"][869][2:])
