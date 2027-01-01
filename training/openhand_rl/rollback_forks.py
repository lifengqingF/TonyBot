"""Development-only rejection. Every survivor must undergo the full evaluator."""
from copy import copy,deepcopy
from concurrent.futures import ProcessPoolExecutor
import json
import sys
from pathlib import Path
import mujoco as mj
import numpy as np
from .route_screen import fixture
from .semantic_rollback import Rollback
from .reduced18_margin_model import bench,LimitedDrive
from .reduced18_nine_screen import latency
from .semantic_trial import Pipeline


def fork(stamp,mode="strict"):
    diagnostic = mode!="strict"
    seed = 20311300 if mode=="width" else 20311212
    h = fixture("reel_4.4_1_lateral","reference" if mode=="width" else "stackLo")
    p,_ = bench(seed,42,.675,support=h.mount)
    m,d = p.model,p.data
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    pipe = Pipeline(m,d,opt,"direct",seed)
    ctrl = Rollback("scale",42,pipe.cal,4.4)
    drive = LimitedDrive(m,d,42,.675)
    delivery = latency("20" if mode=="width" else "jitter",seed,3.25)
    queue = {}
    for ms in range(stamp+1):
        if ms in queue:
            pipe.deliver(ctrl,ms,queue.pop(ms),"thumb" if ms==stamp else None)
        if ms==stamp:
            break
        if ms%20==0:
            queue[ms+delivery(ms)] = pipe.capture(None,d,opt,ms)
        cmd = ctrl.command(ms)
        for _ in range(2):
            drive.apply(cmd)
            p.step()
    assert ctrl.visual.fault=="identity" and len(p.events)==6
    ctrl.command(stamp)
    print(stamp,ctrl.last.round(4),ctrl.retract.round(4),flush=True)
    rng = np.random.default_rng(909)
    sets = [ctrl.rollback]+[tuple(v) for v in rng.uniform(
        [.014,-.095,-.11,-.07,.04,.01,.0],[.060,.065,.035,.02,.28,.19,.105],(140,7))]
    if mode=="slow":
        sets = [ctrl.rollback]+[tuple(v) for v in rng.uniform(
            [.064,-.075,-.085,-.06,.045,.0,0.],[.162,.05,.01,.015,.265,.165,.06],(180,7))]
    if mode=="fixed":
        sets = [(.05,-.031,-.069,-.017,-.18,-.024,.015)]+[tuple(v) for v in rng.uniform(
            [.026,-.065,-.10,-.05,-.26,-.09,0.],[.110,.06,.025,.01,-.12,.02,.065],(160,7))]
    if mode=="width":
        diagnostic = False
        sets = [(w*.001,-.031,-.069,-.017,-.18,-.024,.015) for w in range(25,51)]
    if mode=="peek":
        sets = sets[:1]
    out = []
    limits = np.array([.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)])
    for values in sets:
        q = deepcopy(ctrl)
        q.screen = True
        q.rollback = values
        if mode=="neutral":
            q.variant_name = "neutral"
        if mode in ("fixed","width"):
            q.variant_name = "rollback"
        b = copy(p)
        b.data,b.events,b._pressed,b._contact = copy(d),[],p._pressed.copy(),p._contact.copy()
        first = None
        touching = d.ncon>0
        first_touch = 0. if touching else None
        reason = None
        for i in range(640):
            if i%2==0:
                request = q.command(stamp+i//2)
                if np.any(abs(request)>limits+1e-10):
                    reason = "cap"
                    break
                b.data.ctrl[:] = request
            b.step()
            y = b.data.qpos[len(p.notes):-18]
            lo,hi = m.jnt_range[len(p.notes):-18].T
            if b.events and first is None:
                first = i*.5+.5
            if np.max(m.tendon_lengthspring[:,1]-b.data.ten_length)>=0:
                reason = "slack"
            elif max(np.max(y-hi),np.max(lo-y))>.005:
                reason = "joint"
            elif b.data.ncon:
                a,c = sorted(m.geom(int(k)).name for k in b.data.contact[0].geom)
                if diagnostic and first_touch is None:
                    touching = True
                    first_touch = i*.5
                if not touching or b.data.ncon>1 or (a,c)!=("piano_key_65_surface_0","thumb_pad"):
                    reason = [a,c]
            else:
                touching = False
            if reason:
                break
        if not reason and touching:
            reason = "stuck"
        out.append([values,reason,i*.5,first,first_touch])
    return stamp,out


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        data = dict(pool.map(fork,(3160,3180) if "width" in sys.argv else (3195,3240),[sys.argv[2] if len(sys.argv)>2 else "strict"]*2))
    with Path(sys.argv[1]).open("x") as f:
        json.dump(data,f)
    for k,v in data.items():
        print(k,v[0],sum(not x[1] for x in v))
    print("shared",[i for i,(x,y) in enumerate(zip(*data.values())) if not x[1] and not y[1]])
