"""Isolated M17 excitation with the entire arm free and all collisions enabled."""
from pathlib import Path
import json
import sys
import numpy as np
import mujoco as mj
from .route_screen import fixture
from .semantic_route import Trace
from .reduced18_margin_model import bench,LimitedDrive
from .reduced18_spacing import Spacing
from .reduced18_visual_policy import ramp
from .reduced18_drive import MOTORS


def pathways(m,d):
    # Offline CAD sweep only. Never feed this table to the policy.
    channels = {}
    for motor in MOTORS:
        t = m.tendon(motor+"_pull").id
        start = m.tendon_adr[t]
        channels[motor] = {m.joint(m.wrap_objid[i]).name:1000*m.wrap_prm[i]
                           for i in range(start,start+m.tendon_num[t])
                           if m.wrap_type[i]==mj.mjtWrap.mjWRAP_JOINT}
    return channels


def survey(m):
    d = mj.MjData(m)
    trace = Trace(m)
    result = {}
    for name in trace.columns:
        v = m.joint(name).qposadr[0]
        extent = .25 if name=="wrist_pitch" else .5
        rows = []
        for angle in np.linspace(-extent,extent,21):
            mj.mj_resetData(m,d)
            d.qpos[v] = angle
            mj.mj_forward(m,d)
            trace.before(d)
            trace.sample(d)
            rows.append([float(angle),*trace.rows[-1][:2].tolist(),
                         *trace.rows[-1][[8+trace.columns.index(name),16+trace.columns.index(name)]].tolist()])
        result[name] = rows
    return result


def pilot(seed,design):
    p,_ = bench(seed,42,.675,support=fixture(design,"reference").mount)
    m,d = p.model,p.data
    trace = Trace(m)
    motor = LimitedDrive(m,d,42,.675)
    start = Spacing("scale",42).command(0)
    contacts = clips = 0
    worst = 0.
    for i in range(3000):
        t = (i//2)*.001
        cmd = start.copy()
        cmd[16] += .055*(ramp(t,.35,.12)-ramp(t,.61,.12)-ramp(t,.88,.12)+ramp(t,1.14,.12))
        motor.apply(cmd)
        clips += int(np.max(abs(d.ctrl-cmd))>1e-9)
        trace.before(d)
        p.step()
        trace.sample(d)
        contacts += int(d.ncon>0)
        q = d.qpos[len(p.notes):-18]
        lo,hi = m.jnt_range[len(p.notes):-18].T
        worst = max(worst,np.max(lo-q),np.max(q-hi))
    return dict(seed=seed,design=design,drive=motor.peak,contacts=contacts,events=p.events,
                clips=clips,worst_joint_rad=worst,trace=trace.finish(),survey=survey(m),
                channels=pathways(m,d) if design=="ideal" else None)


if __name__=="__main__":
    rows = [pilot(int(sys.argv[2]),name) for name in ("ideal","0","10","sheave","trim")]
    with Path(sys.argv[1]).open("x") as f:
        json.dump(rows,f,allow_nan=False)
    for row in rows:
        print(row["design"],row["contacts"],row["events"][:1],row["trace"]["limits"]["wrist_rad"])
