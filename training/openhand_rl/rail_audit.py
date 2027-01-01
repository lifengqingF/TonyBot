"""Read-only comparison of static flat paint layouts under a common fixed calibration."""
from pathlib import Path
import argparse
import json
import numpy as np
from .semantic_views import Calibration
from .candeur_reference import FRAME,MARKS,plane


def pixels(cals,target,scale):
    # Restrict to pixel regions on the surveyed plane. Never assume missing
    # or clipped dots have known image centres.
    origins = np.arange(-10*scale,10*scale+1)
    offsets = np.stack(np.meshgrid(origins,origins),axis=-1).reshape(-1,2)
    footprints = []
    for c in cals:
        centers = c.project(target)[0]
        xy = (np.floor(centers*scale)[:,None,:]+.5+offsets)/scale
        rays = np.concatenate((xy,np.full((*xy.shape[:2],1),c.focal_px)),axis=-1)@np.array(c.axes)
        xyz = np.array(c.origin_m)+rays*((.035-c.origin_m[2])/rays[:,:,2:3])
        footprints.append((xy,xyz))
    return footprints


def trial(cal,frame,count,seed,scale=1):
    target = FRAME if frame else MARKS
    radius = .0055 if frame else .004
    grid = pixels(cal,target,scale)
    rng = np.random.default_rng(seed)
    output = []
    for _ in range(count):
        error = rng.uniform(-.00008,.00008,target.shape)
        error[:,2] = 0
        marks = []
        for xy,xyz in grid:
            mask = np.linalg.norm(xyz-target[:,None,:]-error[:,None,:],axis=2)<radius
            for uv,selected in zip(xy,mask):
                seen = uv[selected]
                if len(seen)<24*scale**2 or np.any(abs(seen)>=[159,79]):
                    marks.append(None)
                else:
                    marks.append((np.rint((seen.mean(0)*scale+rng.normal(0,.08,2))*8)/(8*scale)).tolist())
        # Remove only oblique view, then obscure one dot from every view.
        values = {}
        for name,obs in (("full",marks),("no_oblique",marks[:2*len(target)]+[None]*len(target)),
                         ("one_hidden",[None if i%len(target)==0 else v for i,v in enumerate(marks)])):
            result = plane(cal,obs,frame)
            values[name] = None if result is None else result[0]-40
        output.append(dict(delta_mm=(1000*error).tolist(),marks=marks,errors=values))
    return output


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    source = next(Path("artifacts/reduced18/eye-complete").glob("*.json"))
    cfg = json.loads(source.read_text())["rows"][0]["config"]
    cal = [Calibration(**c) for c in cfg["semantic"]["calibration"]]
    rows = {label:trial(cal,frame,300,20313200) for frame,label in enumerate(("original","rigid"))}
    rows["fine"] = trial(cal,True,300,20313200,2)
    for label,records in rows.items():
        for key in records[0]["errors"]:
            errors = [r["errors"][key] for r in records if r["errors"][key] is not None]
            print(label,key,len(errors),max(map(abs,errors),default=None))
    with args.out.open("x") as fp:
        json.dump(rows,fp,separators=(",",":"),allow_nan=False)
