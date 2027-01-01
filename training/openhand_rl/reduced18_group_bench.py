"""H: four independent two-motor digits on a common weighted keyboard."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
from .piano import Piano,PianoKeyParams
from .reduced18_digit import digit
from .reduced18_drive import DT,Drive,drives
from .reduced18_groups import HAND,KEYS,Hand,plan,currents
from .reduced18_train import sources,digest

COLORS = [".02 1 .02 1","1 .02 .02 1",".02 .02 1 1","1 .02 1 1"]


def mount(xml,keys,offset,gaps,stiffness):
    root = ET.fromstring(xml)
    world = root.find("worldbody")
    specs = []
    # Reuse the exact passive index geometry for each prototype digit.
    for i,name in enumerate(HAND):
        body = ET.fromstring(digit(xml,keys,offset,gaps[i],3.5,stiffness)).find(
            "./worldbody/body[@name='link0']")
        pos = list(map(float,body.get("pos").split()))
        pos[0] += (i-1.5)*.0235 - next(k.x_m for k in keys if k.midi==60)
        body.set("pos"," ".join(map(str,pos)))
        for e in body.iter():
            if e.tag=="geom":
                # Share keyboard bit 2 but only accept other digit bits and key bit 1.
                e.set("contype",str(2|(4<<i)))
                e.set("conaffinity",str(1|(60^(4<<i))))
                if e.get("name")=="pad":
                    e.set("rgba",COLORS[i])
            if "name" in e.attrib:
                e.set("name",name+"_"+("spread_hinge" if e.get("name")=="spread" else e.get("name")))
        world.append(body)
        route = {f"{name}_bend{j}":r for j,r in enumerate([.015,.0075,.003])}
        specs.extend([(2*i+1,3.5,route),(2*i+2,1.5,{name+"_spread_hinge":.007})])
    drives(root,specs,stiffness)
    return ET.tostring(root,encoding="unicode")


def bench(seed):
    rng = np.random.default_rng(seed)
    offset = float(rng.choice([-1,1])*rng.uniform(.012,.017))
    gaps = rng.uniform(.0035,.0045,4).tolist()
    stiffness = rng.uniform(1300,1500)
    down = rng.uniform(46,54)
    p = Piano(59,67,PianoKeyParams(downweight_g=down),dt=DT,
              augment_xml=lambda xml,keys:mount(xml,keys,offset,gaps,stiffness))
    p.reset(0)
    return p,dict(seed=seed,offset_m=offset,gaps_m=gaps,stiffness=stiffness,downweight_g=down)


def trial(seed,beats):
    task = plan(beats)
    p,config = bench(seed)
    m,d = p.model,p.data
    m.vis.quality.offsamples = 0
    m.vis.global_.fovy = 20
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.lookat[:] = [0.,.015,.045]
    cam.distance,cam.azimuth,cam.elevation = .14,90.,-45.
    drive,hand = Drive(m,d),Hand(task)
    pads = {m.geom(name+"_pad").id:key for name,key in zip(HAND,KEYS)}
    peak = 0.
    bad = set()
    previous = None
    duration = task[-1].onset+.4
    with mj.Renderer(m,height=120,width=360) as renderer:
        for i in range(round(duration/DT)):
            t = i*DT
            if i%40==0:
                if previous is not None:
                    hand.observe(t,previous)
                renderer.update_scene(d,camera=cam)
                previous = renderer.render().copy()
            if i%2==0:
                request = currents(t,hand.intents(t))
            drive.apply(request)
            p.step()
            peak = max(peak,max(p._contact.values()))
            for c in d.contact:
                a,b = map(int,c.geom)
                if a in p.key_geoms:
                    a,b = b,a
                if b not in p.key_geoms:
                    bad.add("interdigit")
                elif a not in pads:
                    bad.add("nonpad")
                elif pads[a]!=p.key_geoms[b]:
                    bad.add("wrong_key")
    if hand.fault:
        bad.add(hand.fault)
    if len(hand.allowed)!=len(task):
        bad.add("unready")
    if peak>4:
        bad.add("force")
    if drive.peak["rad"]>5:
        bad.add("travel")
    if any(p._pressed.values()) or max(p._contact.values())>.01:
        bad.add("unreleased")
    if any(d.warning.number) or abs(d.time-duration)>1e-6:
        bad.add("physics")
    for key in p.notes:
        actual = [e for e in p.events if e["midi"]==key]
        expected = [s.onset for s in task if s.midi==key]
        if [e["type"] for e in actual]!=["key_on","key_off"]*len(expected):
            bad.add("sequence")
            continue
        for n,target in enumerate(expected):
            on,off = [e["time_s"] for e in actual[2*n:2*n+2]]
            if max(abs(on-target),abs(off-target-.16))>.02000001:
                bad.add("timing")
            if abs(off-on-.16)>.02000001:
                bad.add("hold")
    return dict(config=config,beats=beats,events=p.events,peak_key_N=peak,drive=drive.peak,
                initial_px=hand.origin,last_px=hand.errors,allowed=len(hand.allowed),
                faults=sorted(bad),passed=not bad)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,default=1)
    args = parser.parse_args()
    hashes = {**sources(),**{p.name:digest(p) for p in Path(__file__).parent.glob("reduced18_group*.py")}}
    rows = []
    with args.output.open("x",encoding="utf8",newline="\n") as f:
        for seed in range(args.seed,args.seed+args.count):
            keys = np.random.default_rng(seed+10000).permutation(KEYS).tolist()
            beats = [keys[:2],keys[2:]] if seed%2 else [[k] for k in keys]
            row = trial(seed,beats)
            rows.append(row)
            print(seed,row["faults"],row["allowed"],[(e["midi"],round(e["time_s"]*1000,1)) for e in row["events"]])
            f.seek(0)
            json.dump(dict(sources=hashes,rows=rows,passed=sum(r["passed"] for r in rows)),f,indent=2,allow_nan=False)
            f.truncate()
            f.flush()
