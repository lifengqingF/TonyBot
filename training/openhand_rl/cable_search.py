"""Reject unsafe F4 candidates early. Always qualify through full trials afterward."""
from concurrent.futures import ProcessPoolExecutor
from copy import copy,deepcopy
from itertools import product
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
    motor = LimitedDrive(m,d,42,.675)
    pipe = Pipeline(m,d,mj.MjvOption(),"direct",20310300)
    ctrl = CableGuard("scale",42,pipe.cal)
    pending = None
    for ms in range(3181):
        if ms%20==0:
            if pending is not None:
                pipe.deliver(ctrl,ms,pending,"thumb" if ms==3180 else None)
            pending = pipe.capture(None,d,None,ms)
        if ms==3180:
            break
        cmd = ctrl.command(ms)
        for _ in range(2):
            motor.apply(cmd)
            p.step()
    assert ctrl.visual.fault=="identity" and len(p.events)==6
    results = []
    for values in product((.020,.032),(-.03,.025),(-.07,),(-.05,),(.055,.115,.16),(-.10,-.05,.0,.05,.10),(.0,.022)):
        q = deepcopy(ctrl)
        q.unload = values
        b = copy(p)
        b.data = copy(d)
        b.events = []
        b._pressed = p._pressed.copy()
        drive = LimitedDrive(m,b.data,42,.675)
        drive.temp[:] = motor.temp
        reason = None
        for i in range(600):
            if i%2==0:
                request = q.command(3180+i//2)
            drive.apply(request)
            b.step()
            y = b.data.qpos[len(p.notes):-18]
            lo,hi = m.jnt_range[len(p.notes):-18].T
            if b.data.ncon:
                reason = [m.geom(int(g)).name for g in b.data.contact[0].geom]
            elif b.events or drive.peak["slack_steps"] or np.max(abs(request-b.data.ctrl))>1e-9:
                reason = ["actuation_or_event"]
            elif max(np.max(y-hi),np.max(lo-y))>.005:
                reason = ["joint"]
            if reason:
                break
        results.append([values,reason,i/2])
    return name,results


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = dict(pool.map(screen,("fitted","pair")))
    with Path(sys.argv[1]).open("x") as f:
        json.dump(rows,f)
    print([x[0] for x,y in zip(*rows.values()) if not x[1] and not y[1]][:5])
