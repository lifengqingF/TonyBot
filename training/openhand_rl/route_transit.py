"""Offline routing diagnostics, never imported by the policy."""
from pathlib import Path
import json
import sys
import numpy as np
import mujoco as mj
from .route_screen import fixture
from .semantic_route import NAMES
from .reduced18_margin_model import bench


def straight_gap(a,b,c,d):
    # Minimize the gap on the two segments, including all four boundaries.
    u,v = b-a,d-c
    s,t = np.linalg.lstsq(np.column_stack((u,-v)),c-a,rcond=None)[0]
    candidates = [(x,np.clip((a+x*u-c)@v/(v@v),0,1)) for x in (0,1)]
    candidates += [(np.clip((c+y*v-a)@u/(u@u),0,1),y) for y in (0,1)]
    if 0<=s<=1 and 0<=t<=1:
        candidates.append((s,t))
    return min(np.linalg.norm(a+x*u-c-y*v) for x,y in candidates)


def audit(row):
    p,_ = bench(20310300,42,.675,support=fixture("trim","reference").mount)
    m,d = p.model,p.data
    trace = row["config"]["route"]
    joints = ("wrist_pitch","yaw","pitch","roll","elbow_hinge","turn","wrist","dev")
    indices = [trace["columns"].index(j+"_rad") for j in joints]
    addresses = [m.joint(j).qposadr[0] for j in joints]
    # Two hypothetical hand pass-through lines 25 mm from either side of the wrist.
    delta = []
    gaps = []
    for sample in trace["trace"]:
        d.qpos[addresses] = np.asarray(sample)[indices]
        mj.mj_forward(m,d)
        parent = m.joint("elbow_hinge").bodyid[0]
        child = m.joint("wrist").bodyid[0]
        def site(body,point):
            return d.xpos[body]+d.xmat[body].reshape(3,3)@point
        delta.append([1000*np.linalg.norm(site(parent,[.295,y,0])-site(child,[.025,y,0]))-50
                      for y in (-.006,0,.006)])
        # Wrapped segments 4-6 omitted. No solid-envelope inference from this check.
        paths = [[d.site(f"{name}_{i}").xpos.copy() for i in range(9)] for name in NAMES]
        a,b = paths
        gaps.append(min((1000*straight_gap(a[i],a[i+1],b[j],b[j+1]),i,j)
                        for i in (0,1,2,3,6,7) for j in (0,1,2,3,6,7)))
    delta = np.array(delta)
    return dict(samples=len(gaps),wrist_delta_mm=np.array([delta.min(0),delta.max(0)]).tolist(),
                closest_straight_mm_segments=min(gaps))


if __name__=="__main__":
    result = audit(json.loads(Path(sys.argv[1]).read_text())["rows"][0])
    with Path(sys.argv[2]).open("x") as f:
        json.dump(result,f)
    print(result)
