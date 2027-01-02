"""Offline assembly-envelope audit only. No state changes to live trials."""
import sys
import csv
import json
from pathlib import Path
import mujoco as mj
import numpy as np
from .bowden_layout import evaluate
from .route_screen import fixture
from .exit_bridge import mount
from .reduced18_case_boundary import enclose
from .semantic_candeur import keyboard


def scan(source):
    row = json.loads(source.read_text())["rows"][0]
    c = row["config"]
    assembly = fixture("stage2","reference")
    piano,_ = keyboard(c["seed"],42,.675,lambda xml:mount(enclose(assembly.mount(xml))),
                       c["piece"],d5_g=54)
    m,d = piano.model,piano.data
    axes = ("yaw","pitch","roll","elbow_hinge","turn","wrist","dev")
    indices = [m.joint(a).qposadr[0] for a in axes]
    for ms,_,_,_,*angles in row["arm"]:
        d.qpos[indices] = angles
        mj.mj_forward(m,d)
        center = d.body("exit_carrier").xpos
        wrist = d.xanchor[m.joint("wrist").id]
        shoulder = d.xanchor[m.joint("yaw").id]
        result = dict(file=source.name,ms=ms,**dict(zip(axes,angles)),
                      center_to_wrist_mm=1000*np.linalg.norm(wrist-center),
                      shoulder_gravity_mNm=1.2*9.81*np.linalg.norm((center-shoulder)[:2]))
        try:
            envelope = evaluate(m,d,-1)
        except ValueError:
            result.update(feasible=False)
        else:
            result.update(feasible=True,**{k:v for k,v in envelope.items() if k!="points_mm"})
        yield result


if __name__=="__main__":
    rows = [r for p in sorted(Path("artifacts/reduced18/beam-pair").glob("*54-normal.json")) for r in scan(p)]
    with open(sys.argv[1],"x",newline="") as out:
        table = csv.DictWriter(out,list(dict.fromkeys(k for row in rows for k in row)),lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    print(len(rows))
