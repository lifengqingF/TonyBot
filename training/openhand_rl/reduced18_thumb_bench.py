"""H: physical thumb press with camera-only observation and transport faults."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from .piano import Piano,PianoKeyParams
from .reduced18_drive import Drive,DT,add,drives
from .reduced18_reach import template
from .reduced18_thumb_policy import Thumb
from .reduced18_train import sources,digest


def mount(xml,keys,offset,gap,k,arm=None):
    root = ET.fromstring(xml)
    ref = next(key for key in keys if key.midi==60)
    thumb,specs,_ = template("thumb")
    body = thumb.find("worldbody/body")
    root.append(thumb.find("equality"))
    tip = body.find("body/body")
    for geom in body.iter("geom"):
        geom.set("size",".003")
        geom.set("contype","2")
        geom.set("conaffinity","1")
    tip.find("geom").set("fromto","0 0 0 0 .014 0")
    tip.find("geom").set("mass",".003")
    add(tip,"geom",type="sphere",name="pad",rgba=".02 1 .02 1",size=".005",
        pos="0 .020 0",mass=".003",contype="2",conaffinity="1",solref=".003 1")
    pos = [ref.x_m-offset,ref.reference_y_m-.081,ref.top_z_m+.005+gap]
    specs = [(i,4.5 if i==11 else 3.,route) for i,_,route in specs]
    if arm is None:
        body.set("pos"," ".join(map(str,pos)))
        root.find("worldbody").append(body)
    else:
        specs.extend(arm(root,body,pos))
    drives(root,specs,k)
    return ET.tostring(root,encoding="unicode")


def bench(seed,arm=None):
    rng = np.random.default_rng(seed)
    offset = float(rng.choice([-1,1])*rng.uniform(.009,.014))
    gap = rng.uniform(.004,.005)
    down = rng.uniform(46,54)
    stiffness = rng.uniform(1300,1500)
    p = Piano(59,62,PianoKeyParams(downweight_g=down),dt=DT,
              augment_xml=lambda xml,keys:mount(xml,keys,offset,gap,stiffness,arm))
    p.reset(0)
    return p,dict(seed=seed,offset=offset,gap=gap,down=down,k=stiffness)


def trial(seed,policy,delay=20,loss=None,group=None):
    if delay not in (20,40,60,80):
        raise ValueError("transport delay in ms")
    p,config = bench(seed,None if group is None else group.mount)
    m,d = p.model,p.data
    m.vis.quality.offsamples = 0
    m.vis.global_.fovy = 20
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.lookat[:] = [0.,.015,.045]
    cam.distance,cam.azimuth,cam.elevation = .14,90.,-45.
    drive = Drive(m,d)
    ctrl = Thumb(policy) if group is None else group.controller(policy)
    pad = m.geom("pad").id
    bad,track,queue = set(),[],[]
    peak = 0.
    contacts = []
    onset = .38 if group is None else group.onset
    duration = onset+.4
    with mj.Renderer(m,height=120,width=200 if group is None else 360) as renderer:
        for i in range(round(duration/DT)):
            t = i*DT
            if i%40==0 and (loss is None or i//2<loss):
                renderer.update_scene(d,camera=cam)
                queue.append(renderer.render().copy())
                if len(queue)>delay//20:
                    ctrl.observe(t,queue.pop(0))
                    track.append(ctrl.error)
            if i%2==0:
                request = ctrl.command(t)
            drive.apply(request)
            p.step()
            if group is not None:
                group.evaluate(p,i)
            peak = max(peak,sum(p._contact.values()))
            if d.ncon:
                if not contacts or contacts[-1][1]!=i-1:
                    contacts.append([i,i])
                contacts[-1][1] = i
            for c in d.contact:
                a,b = map(int,c.geom)
                if a in p.key_geoms:
                    a,b = b,a
                if a!=pad:
                    bad.add("nonpad")
                if p.key_geoms.get(b)!=60:
                    bad.add("wrong_contact")
                if t<policy[2] or t>onset+.25:
                    bad.add("unplanned_contact")
    if p.events and p.events[-1]["type"]=="key_off" and any(a*DT>p.events[-1]["time_s"] for a,b in contacts):
        bad.add("recontact")
    if ctrl.abort:
        bad.add(ctrl.abort)
    if not ctrl.ready:
        bad.add("unready")
    if peak>4:
        bad.add("force")
    if drive.peak["rad"]>5:
        bad.add("travel")
    if drive.peak["slack_steps"]:
        bad.add("slack")
    if any(p._pressed.values()) or max(p._contact.values())>.01:
        bad.add("unreleased")
    if any(d.warning.number) or abs(d.time-duration)>1e-6:
        bad.add("physics")
    times = [round(e["time_s"]*1000,3) for e in p.events]
    if [(e["midi"],e["type"]) for e in p.events]!=[(60,"key_on"),(60,"key_off")]:
        bad.add("sequence")
    else:
        if abs(times[0]-onset*1000)>20 or abs(times[1]-onset*1000-160)>20:
            bad.add("timing")
        if not 140<=round(times[1]-times[0],3)<=180:
            bad.add("hold")
    extra = {} if group is None else group.result(bad)
    return dict(config=config,policy=policy,delay=delay,loss=loss,events=p.events,times=times,
                contact_steps=contacts,peak_N=peak,drive=drive.peak,track=track,faults=sorted(bad),passed=not bad,**extra)


def main(factory=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,default=1)
    parser.add_argument("--policy",type=float,nargs=4,required=True)
    parser.add_argument("--stress",action="store_true")
    parser.add_argument("--loss",action="store_true")
    args = parser.parse_args()
    files = list(Path(__file__).parent.glob("reduced18_thumb*.py"))+[Path(__file__).with_name("reduced18_reach.py"),
            Path(__file__).with_name("reduced18_visual_policy.py")]
    hashes = {**sources(),**{p.name:digest(p) for p in files}}
    rows = []
    with args.output.open("x",encoding="utf8",newline="\n") as f:
        for n in range(args.count):
            delay = (20,40,60,80)[n%4] if args.stress else 20
            loss = (160,440)[n%2] if args.loss else None
            row = trial(args.seed+n,args.policy,delay,loss,None if factory is None else factory())
            rows.append(row)
            print(n,row["times"],round(row["peak_N"],2),row["faults"],
                  [round(x,1) if x is not None else None for x in row["track"][::10]],row.get("reach"),row["contact_steps"][:5])
            f.seek(0)
            json.dump(dict(sources=hashes,rows=rows,passed=sum(r["passed"] for r in rows)),f,indent=2,allow_nan=False)
            f.truncate()
            f.flush()


if __name__=="__main__":
    main()
