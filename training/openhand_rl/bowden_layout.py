"""Offline constant-length routing envelope. Never modifies the dynamics."""
import json
from pathlib import Path
import sys
import numpy as np
import mujoco as mj
from .route_screen import fixture
from .reduced18_margin_model import bench


def unit(x):
    return x/np.linalg.norm(x)


def cubic(a,b,c,d):
    t = np.linspace(0,1,101)[:,None]
    u = 1-t
    return u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d


def evaluate(m,d,sign,offset=.028,cassette=False):
    i,j = [m.joint(k).bodyid[0] for k in ("yaw","elbow_hinge")]
    shoulder = d.xpos[i]
    elbow = d.xpos[j]
    fore = d.xmat[j].reshape(3,3)
    upper = d.xmat[i].reshape(3,3)
    start = shoulder+np.array([sign*.030,-.110,0])
    if cassette:
        start = shoulder+np.array([sign*.005,-.110,-sign*.004])
    end = elbow+fore@np.array([.275,-sign*offset,sign*.012])
    side = -upper[:,1]*sign

    tangent = unit(upper[:,0]+fore[:,0])
    outside = unit(upper[:,0]-fore[:,0])
    def path(h):
        corner = elbow+side*.032+outside*h
        return np.vstack([cubic(start,start+.12*np.array([0,1,0]),corner-.120*tangent,corner),
                          cubic(corner,corner+.120*tangent,end-.105*fore[:,0],end)[1:]])
    def length(p):
        return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
    left,right = 0.,.22
    if not length(path(left))<=.82<=length(path(right)):
        raise ValueError("no length solution in available envelope")
    for _ in range(26):
        mid = (left+right)/2
        if length(path(mid))<.82:
            left = mid
        else:
            right = mid
    p = path(mid)
    segments = np.diff(p,axis=0)
    ds = np.linalg.norm(segments,axis=1)
    direction = segments/ds[:,None]
    angles = np.arccos(np.clip((direction[1:]*direction[:-1]).sum(1),-1,1))
    radius = np.min((ds[1:]+ds[:-1])*.5/np.maximum(angles,1e-12))
    def gap(origin,axis,limit):
        rel = p-origin
        along = np.clip(rel@axis,0,limit)
        return float(np.linalg.norm(rel-along[:,None]*axis,axis=1).min()-.018-.0015)
    return dict(length_mm=length(p)*1000,min_radius_mm=1000*radius,bend_rad=angles.sum(),
                upper_gap_mm=1000*gap(shoulder,upper[:,0],.32),
                fore_gap_mm=1000*gap(elbow,fore[:,0],.32),
                bow_mm=mid*1000,points_mm=(p[::10]*1000).round(3).tolist())


def derivatives():
    p,_ = bench(20295400,42,.675,support=fixture("bowden","reference").mount)
    m,d = p.model,p.data
    for sign in (1,-1):
        values = []
        for joint in ("yaw","pitch","roll","elbow_hinge","turn"):
            angles = []
            for x in (-.001,.001):
                mj.mj_resetData(m,d)
                d.joint(joint).qpos[0] = x
                mj.mj_forward(m,d)
                angles.append(evaluate(m,d,sign)["bend_rad"])
            values.append((angles[1]-angles[0])/.002)
        yield values


def check(source,offset=.028,cassette=False):
    r = json.loads(source.read_text())["rows"][0]
    p,_ = bench(r["config"]["seed"] if "seed" in r["config"] else 20310300,42,.675,
                support=fixture("bowden","reference").mount)
    m,d = p.model,p.data
    q = [m.joint(x).qposadr[0] for x in ("yaw","pitch","roll","elbow_hinge","turn","wrist","dev")]
    out = []
    for sample in r["arm"]:
        d.qpos[q] = sample[4:]
        mj.mj_forward(m,d)
        for sign in (-1,1):
            out.append(dict(ms=sample[0],sign=sign,**evaluate(m,d,sign,offset,cassette)))
    return out


if __name__=="__main__":
    rows = check(Path(sys.argv[1]),float(sys.argv[3]) if len(sys.argv)>3 else .028)
    with Path(sys.argv[2]).open("x") as f:
        json.dump(rows,f)
    for k in ("length_mm","min_radius_mm","bend_rad","upper_gap_mm","fore_gap_mm","bow_mm"):
        print(k,min(r[k] for r in rows),max(r[k] for r in rows))
