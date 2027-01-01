"""H: fixed RGB camera and motor-only index benchmark."""
import argparse
import json
from pathlib import Path
import mujoco as mj
import numpy as np
from .reduced18_digit import bench
from .reduced18_drive import DT,Drive
from .reduced18_visual_policy import VisualPolicy
from .reduced18_train import sources,digest


def trial(seed, policy):
    p,config = bench(seed)
    m,d = p.model,p.data
    m.geom("pad").rgba[:] = [.02,1.,.02,1.]
    m.vis.quality.offsamples = 0
    m.vis.global_.fovy = 20
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.lookat[:] = [0.,.015,.045]
    cam.distance,cam.azimuth,cam.elevation = .14,90.,-45.
    drive,ctrl = Drive(m,d),VisualPolicy(*policy)
    bones = {m.geom(f"bone{i}").id for i in range(3)}
    bad,track = set(),[]
    peak = depth = 0.
    previous = None
    with mj.Renderer(m,height=120,width=160) as renderer:
        for i in range(round(.7/DT)):
            if i%40==0:
                if previous is not None:
                    ctrl.observe(previous)
                    track.append(ctrl.latest)
                    if ctrl.latest is None:
                        bad.add("lost_marker")
                renderer.update_scene(d,camera=cam)
                previous = renderer.render().copy()
            if i%2==0:
                request = ctrl.command(i*DT)
            drive.apply(request)
            p.step()
            peak = max(peak,sum(p._contact.values()))
            depth = max(depth,p.depth_m(60)*1000)
            if any(n!=60 and f>0 for n,f in p._contact.items()):
                bad.add("wrong_contact")
            if any(bones.intersection(c.geom) for c in d.contact):
                bad.add("nonpad")
    if peak>4:
        bad.add("force")
    if drive.peak["rad"]>5:
        bad.add("travel")
    if any(p._pressed.values()) or max(p._contact.values())>.01:
        bad.add("unreleased")
    if any(d.warning.number) or abs(d.time-.7)>1e-6:
        bad.add("physics")
    times = [round(e["time_s"]*1000,3) for e in p.events]
    if [(e["midi"],e["type"]) for e in p.events]!=[(60,"key_on"),(60,"key_off")]:
        bad.add("sequence")
    else:
        if abs(times[0]-300)>20 or abs(times[1]-460)>20:
            bad.add("timing")
        if not 140<=round(times[1]-times[0],3)<=180:
            bad.add("hold")
    return dict(config=config,policy=policy,events=p.events,times_ms=times,peak_N=peak,
                depth_mm=depth,drive=drive.peak,track=track,faults=sorted(bad),passed=not bad)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,default=1)
    parser.add_argument("--policy",type=float,nargs=3,required=True)
    args = parser.parse_args()
    hashes = {**sources(),**{p.name:digest(p) for p in Path(__file__).parent.glob("reduced18_visual*.py")}}
    rows = []
    with args.output.open("x",encoding="utf8",newline="\n") as f:
        for seed in range(args.seed,args.seed+args.count):
            row = trial(seed,args.policy)
            rows.append(row)
            print(seed,row["times_ms"],round(row["peak_N"],2),row["faults"],[None if x is None else round(x[0],1) for x in row["track"][::10]])
            f.seek(0)
            json.dump(dict(sources=hashes,rows=rows,passed=sum(r["passed"] for r in rows)),f,indent=2,allow_nan=False)
            f.truncate()
            f.flush()
