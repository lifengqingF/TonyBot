"""One second of constant home currents. Observations are evaluator-only."""
from pathlib import Path
import json
import sys
import numpy as np
from .semantic_passive import hardware
from .semantic_mass import VARIANTS,ARM
from .reduced18_margin_model import bench,LimitedDrive
from .reduced18_spacing import Spacing


def test(seed,design):
    fixture = hardware("reference",design)
    p,cfg = bench(seed,42,.675,support=fixture.mount)
    m,d = p.model,p.data
    drive = LimitedDrive(m,d,42,.675)
    a = Spacing("scale",42).command(0)
    initial = d.site("wrist_B").xpos.copy()
    masses = [m.body_mass[m.joint(x).bodyid[0]] for x in ("yaw","elbow_hinge")]
    bias = {x:float(m.qpos_spring[m.joint(x).qposadr[0]]*m.joint(x).stiffness[0]) for x in ARM}
    hits = peak = excursion = drift = 0.
    for i in range(2000):
        drive.apply(a)
        p.step()
        hits += bool(d.ncon)
        q = d.qpos[len(p.notes):-18]
        lo,hi = m.jnt_range[len(p.notes):-18].T
        excursion = max(excursion,np.max(lo-q),np.max(q-hi))
        peak = max(peak,max(p._contact.values()))
        if i==1799:
            tail = d.site("wrist_B").xpos.copy()
        if i>=1800:
            drift = max(drift,np.linalg.norm(d.site("wrist_B").xpos-tail)*1000)
    return dict(seed=seed,name=design,tube_kg=masses,bias=bias,current=a.tolist(),
                drive=drive.peak,events=p.events,contact_steps=hits,peak_N=peak,
                excursion=float(excursion),tail_mm=float(drift),
                wrist_mm=((d.site("wrist_B").xpos-initial)*1000).tolist(),
                clear=bool(not hits and not p.events and not drive.peak["slack_steps"]
                           and excursion<=.005 and not any(w.number for w in d.warning)))


if __name__=="__main__":
    rows = [test(int(sys.argv[2]),design) for design in ("stock",*VARIANTS)]
    with Path(sys.argv[1]).open("x") as f:
        json.dump(rows,f,allow_nan=False,indent=2)
    for r in rows:
        print(r["name"],r["clear"],r["tube_kg"][0],round(r["wrist_mm"][2],3),
              round(r["tail_mm"],4),r["contact_steps"],len(r["events"]))
