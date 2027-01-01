"""Screen shared nominal and F4 fault runs before whole-scale verification."""
from concurrent.futures import ProcessPoolExecutor
from copy import copy,deepcopy
import json
import sys
from pathlib import Path
import numpy as np
import mujoco as mj
from .route_screen import fixture
from .reduced18_margin_model import bench,LimitedDrive
from .semantic_trial import Pipeline
from .semantic_cable_guard import CableGuard


def screen(name):
    p,_ = bench(20310300,42,.675,support=fixture(name,"reference").mount)
    m,d = p.model,p.data
    pipe = Pipeline(m,d,mj.MjvOption(),"direct",20310300)
    ctrl = CableGuard("scale",42,pipe.cal)
    motor = LimitedDrive(m,d,42,.675)
    pending = None
    for ms in range(3120):
        if ms%20==0:
            if pending is not None:
                pipe.deliver(ctrl,ms,pending,None)
            pending = pipe.capture(None,d,None,ms)
        cmd = ctrl.command(ms)
        for _ in range(2):
            motor.apply(cmd)
            p.step()
    results = []
    for onset,width in [(i,j) for j in (82,86,90,94) for i in (92,95,98,101)]:
        scores = []
        for stop in (True,False):
            q = deepcopy(ctrl)
            q.attack = onset*.001,width*.001
            b = copy(p)
            b.data = copy(d)
            b.events = []
            b._pressed = p._pressed.copy()
            sensor = deepcopy(pipe.provider.rng)
            last = pending
            drive = LimitedDrive(m,b.data,42,.675)
            drive.temp[:] = motor.temp
            faults = set()
            contact = False
            spans = 0
            for ms in range(3120,3510):
                if ms%20==0 and not q.visual.fault:
                    pipe.deliver(q,ms,last,"thumb" if ms==3180 and stop else None)
                    last = pipe.capture(None,b.data,None,ms)
                request = q.command(ms)
                for _ in range(2):
                    drive.apply(request)
                    b.step()
                    if b.data.ncon and not contact:
                        spans += 1
                    contact = bool(b.data.ncon)
                    if drive.peak["slack_steps"] or np.max(abs(request-b.data.ctrl))>1e-9:
                        faults.add("drive")
                    y = b.data.qpos[len(p.notes):-18]
                    lo,hi = m.jnt_range[len(p.notes):-18].T
                    if max(np.max(y-hi),np.max(lo-y))>.005:
                        faults.add("joint")
                if faults or (stop and spans):
                    break
            times = [round(e["time_s"]*1000,1) for e in b.events]
            if stop and (spans or times):
                faults.add("contact")
            if not stop and (len(times)!=2 or spans!=1 or abs(times[0]-3250)>20
                             or abs(times[1]-3410)>20 or abs(times[1]-times[0]-160)>20):
                faults.add("press")
            scores.append([sorted(faults),times,spans,drive.peak["min_N"]])
            pipe.provider.rng = sensor
        results.append([onset,width,scores])
    return name,results


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = dict(pool.map(screen,("fitted","pair")))
    with Path(sys.argv[1]).open("x") as f:
        json.dump(rows,f)
    print([x for x,y in zip(*rows.values()) if not any(s[0] for s in x[2]+y[2])])
