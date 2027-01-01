"""Fork the simulated plant before each 1 ms command. No state feedback."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import copy,deepcopy
import json
from pathlib import Path
import mujoco as mj
import numpy as np
from .reduced18_margin_model import bench,LimitedDrive
from .reduced18_drive import MOTORS
from .reduced18_nine_screen import FIXTURES
from .reduced18_train import digest
from .semantic_trial import Pipeline
from .semantic_brake_control import Brake


def energy(p,name):
    # Evaluate at the integration boundary on a scratch copy. mj_step's
    # cached tendon coordinates otherwise lag integrated qpos by one step.
    m,d = p.model,copy(p.data)
    mj.mj_forward(m,d)
    ids = [m.tendon(MOTORS[i]+suffix).id for i in
           ((8,9,10) if name=="thumb" else (0,1)) for suffix in ("_pull","_return")]
    extension = np.maximum(0,d.ten_length[ids]-m.tendon_lengthspring[ids,1])
    cable = 500*np.dot(m.tendon_stiffness[ids],extension**2)
    j = m.joint(name+"_compression")
    x = d.qpos[j.qposadr[0]]
    return dict(cable_mJ=float(cable),pad_mJ=float(500*j.stiffness[0]*x*x),
                compression_mm=float(x*1000))


def branch(parent,source,policy,ms,n,name,hold):
    p = copy(parent)
    p.data = d = copy(parent.data)
    p._pressed = parent._pressed.copy()
    p.events = []
    motor = copy(source)
    motor.d,motor.temp,motor.peak = d,source.temp.copy(),source.peak.copy()
    motor.log,motor.windows = [],deepcopy(source.windows)
    ctrl = deepcopy(policy)
    ctrl.visual.fault = "identity"
    before = d.ctrl.copy()
    depth = peak = p.depth_m(n)*1000
    start = dict(detect_ms=ms,trusted_ms=ctrl.visual.stamp,received_ms=ctrl.visual.last,
                 depth_mm=depth,speed_mm_s=1000*p.velocity_m_s(n),
                 force_N=p._contact[n],prior_A=before.tolist(),**energy(p,name))
    from .semantic_passive import Meter
    meter = Meter(p.model,name)
    first_change = turn = separation = None
    worst = 0.
    active = bool(d.ncon)
    contacts = []
    faults = set()
    peak_ms = ms
    sliders = [p.model.joint(x+"_compression").qposadr[0] for x in
               ("index","middle","ring","little","thumb")]
    pad = p.model.geom(name+"_pad").id
    low = 0.
    for i in range(hold*2):
        if i%2==0:
            command = ctrl.command(ms+i//2)
        motor.apply(command)
        if np.max(abs(command-d.ctrl))>1e-9:
            faults.add("limiter")
        if first_change is None and np.max(abs(before-d.ctrl))>1e-9:
            first_change = ms+i*.5
            start["changed_A"] = d.ctrl.tolist()
        meter.sample(d)
        p.step()
        meter.finish_step(d)
        now = ms+.5*(i+1)
        h = p.depth_m(n)*1000
        if h>peak:
            peak,peak_ms = h,now
        if turn is None and peak>depth+.001 and p.velocity_m_s(n)<=0:
            turn = now
        if turn is not None:
            low = min(low,p.velocity_m_s(n)*1000)
        worst = max(worst,max(p._contact.values()))
        if d.ncon and not active:
            contacts.append(now)
        if active and not d.ncon and separation is None:
            separation = now
        active = bool(d.ncon)
        for c in d.contact:
            a,b = map(int,c.geom)
            if p.key_geoms.get(a)==n:
                a,b = b,a
            if a!=pad or p.key_geoms.get(b)!=n:
                faults.add("other_contact")
            if c.dist<-.001:
                faults.add("penetration")
        q = d.qpos[len(p.notes):-18]
        lo,hi = p.model.jnt_range[len(p.notes):-18].T
        if d.qpos[sliders].max()>.0031:
            faults.add("cushion")
        if max(np.max(lo-q),np.max(q-hi))>.005:
            faults.add("joint")
    if motor.peak["slack_steps"] or motor.peak["rad"]>5:
        faults.add("drive")
    if worst>4:
        faults.add("force")
    if max(p._contact.values())>.01 or active or any(p._pressed.values()) or any(w.number for w in d.warning):
        faults.add("unsettled")
    return dict(**start,changed_ms=first_change,peak_mm=peak,peak_ms=peak_ms,
                travel_mm=peak-depth,reverse_ms=turn,rebound_mm_s=low,
                separated_ms=separation,contact_starts_ms=contacts,events=p.events,
                unload=meter.read(),max_N=worst,drive=motor.peak,faults=sorted(faults),
                quiet=not p.events,clean=not (contacts or p.events or faults))


def sweep(job):
    directory,seed,profile,n,lo,hi,hold,fixture,*extra = job
    from .semantic_passive import hardware,Meter
    design = extra[0] if extra else "stock"
    p,cfg = bench(seed,42,.675,support=hardware(fixture,design).mount)
    m,d = p.model,p.data
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    pipe = Pipeline(m,d,opt,"direct",seed)
    ctrl = Brake("scale",42,pipe.cal,profile)
    drive = LimitedDrive(m,d,42,.675)
    cue = next(c for c in ctrl.task if c.midi==n)
    beat = round(1000*cue.on)
    loading = Meter(m,cue.name)
    rows = []
    first = None
    pending = None
    for ms in range(beat+250):
        if ms%20==0:
            if pending is not None:
                pipe.deliver(ctrl,ms,pending,None)
            pending = pipe.capture(None,d,opt,ms)
        if lo<=ms-beat<=hi and not any(e["midi"]==n for e in p.events):
            rows.append(branch(p,drive,ctrl,ms,n,cue.name,hold))
        cmd = ctrl.command(ms)
        for j in range(2):
            measure = ms>=beat-160 and not any(e['midi']==n for e in p.events)
            if measure:
                loading.sample(d)
            drive.apply(cmd)
            p.step()
            if measure:
                loading.finish_step(d)
            if p._contact[n]>0 and first is None:
                first = ms+.5*(j+1)
    if ctrl.abort is not None or not any(e["midi"]==n for e in p.events):
        cfg["failed_onset"] = True
    payload = dict(design=design,load=loading.read(),profile=profile,fixture=fixture,seed=seed,config=cfg,midi=n,
                   beat_ms=beat,press_mm=p.params.press_mm,horizon_ms=hold,
                   nominal_contact_ms=first,nominal_events=p.events,rows=rows,
                   hashes={f.name:digest(f) for f in Path(__file__).parent.glob("*.py")
                           if f.name.startswith(("semantic","reduced18","piano."))})
    path = directory/f"{design}-{profile}-{n}-{lo}.json"
    path.write_text(json.dumps(payload,allow_nan=False))
    return path.name,len(rows),sum(r["quiet"] for r in rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--workers",type=int,default=6)
    parser.add_argument("--fixture",choices=list(FIXTURES),default="reference")
    parser.add_argument("--profiles",nargs="+",choices=["original","fast","gentle","split","soft","thumb14"],
                        default=["original","fast","gentle"])
    parser.add_argument("--start",type=int,default=-120)
    parser.add_argument("--end",type=int,default=20)
    parser.add_argument("--hold",type=int,default=320)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    jobs = [(args.out,args.seed,profile,n,args.start,args.end,args.hold,args.fixture)
            for profile in args.profiles for n in (60,62)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(sweep,jobs):
            print(result,flush=True)
