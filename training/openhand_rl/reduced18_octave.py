"""Independent scoring of real weighted-key contacts on the full motor rig."""
import argparse
from dataclasses import replace,asdict
import json
from pathlib import Path
import mujoco as mj
import numpy as np
from .reduced18_full import DIGITS,build,camera,layout
from .piano import Piano,PianoKeyParams
from .reduced18_drive import Drive,DT
from .reduced18_sight import detect
from .reduced18_octave_policy import Octave,plan,NOTES,SEGMENTS
from .reduced18_train import sources,digest


def corrupt(spots,kind):
    a,b,*rest = spots
    if kind=="mixed":
        a = replace(a,capture=a.capture-1)
    elif kind=="overlap":
        a = replace(a,u=b.u,v=b.v)
    elif kind=="order":
        return tuple(replace(s,capture=s.capture-40) for s in spots)
    return a,b,*rest


def bench(seed):
    rng = np.random.default_rng(seed)
    cfg = dict(offset=rng.uniform(-.001,.001),gap=rng.uniform(.004,.005),
               stiffness=rng.uniform(1300,1500))
    down = rng.uniform(46,54)
    piano = Piano(55,72,PianoKeyParams(downweight_g=down),dt=DT,
                  augment_xml=lambda xml,keys:build(xml,keys,**cfg))
    piano.reset(0)
    return piano,dict(seed=seed,down=down,**cfg)


def trial(seed,mode,fault=None):
    p,config = bench(seed)
    m,d = p.model,p.data
    cam = camera(m)
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    drive,ctrl = Drive(m,d),Octave(mode)
    task = plan(mode)
    end = task[-1].on+.70
    e4 = next((c.on for c in task if c.midi==64),None)
    need_under = e4 is not None and any(c.midi==65 for c in task)
    geoms = [[m.geom(n+"_pad").id]+[m.geom(n+f"_bone{j}").id for j in range(3)] for n in DIGITS]
    pairs = [(a,b) for j,g in enumerate(geoms) for h in geoms[:j] for a in g for b in h]
    clearance = (1.,0,0,0)
    arm = []
    arm_ids = [m.joint(j).qposadr[0] for j in ("yaw","pitch","roll","elbow_hinge","turn","wrist","dev")]
    bad,contact,track,frames = set(),[],[],[]
    peak = limit = compression = cushion = 0.
    sliders = [m.joint(n+"_compression").qposadr[0] for n in DIGITS]
    pads = {m.geom(n+"_pad").id:n for n in DIGITS}
    pending = None
    wrist = d.site("wrist_B").xpos.copy()
    crossing = None
    pitch = []
    spans = {}
    passed_under = False
    prev = None
    with mj.Renderer(m,height=160,width=320) as renderer:
        for i in range(round(end/DT)):
            t = i*DT
            if i%40==0:
                ms = i//2
                if pending is not None:
                    if fault and ms==round((e4+1.55)*1000) and len(pending)==5:
                        pending = corrupt(pending,fault)
                    ctrl.observe(ms,pending)
                    frames.append([ms,[[s.name,s.capture,round(s.u,2),round(s.v,2)] for s in pending]])
                renderer.update_scene(d,camera=cam,scene_option=opt)
                pending = detect(renderer.render(),ms)
                for a,b in pairs:
                    dist = mj.mj_geomDistance(m,d,a,b,.1,None)
                    if dist<clearance[0]:
                        clearance = (dist,ms,a,b)
                arm.append([ms,*((d.site("wrist_B").xpos-wrist)*1000).round(3).tolist(),
                            *d.qpos[arm_ids].round(6).tolist()])
                if ms%200==0:
                    track.append([ms,layout(p),((d.site("wrist_B").xpos-wrist)*1000).round(2).tolist()])
            if i%2==0:
                request = ctrl.command(i//2)
            drive.apply(request)
            p.step()
            peak = max(peak,sum(p._contact.values()))
            q = d.qpos[len(p.notes):-18]
            lo,hi = m.jnt_range[len(p.notes):-18].T
            cushion = max(cushion,float(d.qpos[sliders].max()*1000))
            limit = max(limit,float(np.maximum(lo-q,q-hi).max()))
            pitch.append(float(d.joint("wrist").qpos[0]))
            delta = (d.geom("thumb_pad").xpos-d.geom("index_pad").xpos)*1000
            if need_under and e4+.25<t<e4+1.85:
                if prev is not None and prev<0<=delta[0] and delta[2]<-8:
                    site = d.geom("thumb_pad").xpos
                    bone = d.geom("index_bone2").xpos
                    crossing = dict(t=t,thumb_minus_index_mm=delta.tolist(),
                                    thumb_minus_distal_mm=((site-bone)*1000).tolist())
                    passed_under = abs(site[1]-bone[1])<.018 and site[2]<bone[2]-.008
                prev = delta[0]
            for c in d.contact:
                a,b = map(int,c.geom)
                if a in p.key_geoms:
                    a,b = b,a
                name = pads.get(a,"other")
                key = p.key_geoms.get(b)
                if a in pads and key is not None:
                    compression = max(compression,float(-c.dist*1000))
                pair = [m.geom(a).name,m.geom(b).name]
                prior = spans.get((a,b))
                if prior is None or prior[1]<i-1:
                    spans[a,b] = [i,i,*pair]
                    contact.append(spans[a,b])
                else:
                    prior[1] = i
                if key is None:
                    bad.add("collision")
                elif name=="other":
                    bad.add("nonpad")
                elif not any(c.name==name and c.midi==key for c in task):
                    bad.add("wrong_digit")
                elif not any(c.name==name and c.midi==key and -.19<t-c.on<.25 for c in task):
                    bad.add("unplanned")
    if ctrl.visual.fault:
        bad.add(ctrl.visual.fault)
    if need_under and not passed_under:
        bad.add("no_under")
    if cushion>3.1 or compression>1:
        bad.add("pad_travel")
    if peak>4:
        bad.add("force")
    if limit>.005:
        bad.add("joint")
    if drive.peak["rad"]>5 or drive.peak["slack_steps"]:
        bad.add("drive")
    if any(d.warning.number) or abs(d.time-end)>1e-6:
        bad.add("physics")
    if any(p._pressed.values()) or max(p._contact.values())>.01:
        bad.add("unreleased")
    if len(ctrl.ready)!=len(task):
        bad.add("unready")
    if [(e["midi"],e["type"]) for e in p.events]!=[(c.midi,ty) for c in task for ty in ("key_on","key_off")]:
        bad.add("sequence")
    else:
        for j,cue in enumerate(task):
            name,on = cue.name,cue.on
            a,b = [e["time_s"] for e in p.events[2*j:2*j+2]]
            if max(abs(a-on),abs(b-on-.16))>.02000001:
                bad.add("timing")
            if abs(b-a-.16)>.02000001:
                bad.add("hold")
            if any(row[0]*DT>b and row[2]==name+"_pad" and row[3].startswith(f"piano_key_{cue.midi}_") for row in contact):
                bad.add("recontact")
    dist,stamp,g1,g2 = clearance
    gap = [dist*1000,stamp,m.geom(g1).name,m.geom(g2).name]
    return dict(config=config,mode=mode,task=[asdict(c) for c in task],events=p.events,peak_N=peak,
                arm=arm,min_gap=gap,
                crossing=crossing,wrist_pitch_rad=[min(pitch),max(pitch)],
                cushion_mm=cushion,penetration_mm=compression,limit=limit,drive=drive.peak,under=bool(passed_under),contacts=contact,track=track,
                frames=frames,abort=ctrl.abort,ready=sorted(ctrl.ready),faults=sorted(bad),
                passed=not bad,sustained=not bad and len(contact)==len(task))


if __name__=="__main__":
    a = argparse.ArgumentParser()
    a.add_argument("output",type=Path)
    a.add_argument("mode",choices=list(SEGMENTS)+list(map(str,NOTES)))
    a.add_argument("--seed",type=int,required=True)
    a.add_argument("--count",type=int,default=1)

    a.add_argument("--fault",choices=["order","mixed","overlap"])
    args = a.parse_args()
    if args.fault and args.mode not in ("cross","scale"):
        a.error("association injections require a crossing")
    rows = []
    hashes = {**sources(),**{p.name:digest(p) for p in Path(__file__).parent.glob("reduced18*.py")}}
    with args.output.open("x",encoding="utf8",newline="\n") as f:
        for seed in range(args.seed,args.seed+args.count):
            row = trial(seed,args.mode,args.fault)
            rows.append(row)
            print(seed,row["faults"],row["abort"],row["ready"],round(row["peak_N"],2),
                  [(e["midi"],round(e["time_s"]*1000,1)) for e in row["events"]],row["contacts"][:3])
            f.seek(0)
            f.write(json.dumps(dict(sources=hashes,rows=rows,fault=args.fault),allow_nan=False))
            f.truncate()
            f.flush()
