"""La Candeur RH opening. Geometric sensing only. Times in seconds."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import numpy as np
from .piano import Piano,PianoKeyParams
from .reduced18_drive import DT
from .reduced18_margin_model import mount
from .reduced18_octave_policy import Cue,FLEX
from .reduced18_visual_policy import ramp
from .reduced18_sight import Tracker
from .semantic_control import spots
from .semantic_views import validate,triangulate

SCORE = Path(__file__).with_name("la_candeur_v1.json")
FINGERS = ("thumb","index","middle","ring","little")
PITCHES = ("C","C#","D","Eb","E","F","F#","G","G#","A","Bb","B")


def midi(pitch):
    return 12*(int(pitch[-1])+1)+PITCHES.index(pitch[:-1])


def plan(spec):
    bars = json.loads(SCORE.read_text(encoding="utf-8-sig"))["bars"]
    cues = []
    second = spec.get("start",1)==2
    for bar in bars[int(second):2]:
        for event in bar["events"]:
            n = midi(event["pitch"])
            finger = event["printed"] or event["inferred"]
            column = -83.+26.95*("CDEFGAB".index(event["pitch"][0])+7*(int(event["pitch"][-1])-5))
            if second:
                column -= 3*26.95
            cues.append(Cue(n,FINGERS[finger-1],.55+.9*len(cues),column))
    if not 1<=spec["count"]<=len(cues):
        raise ValueError("opening only")
    return tuple(cues[:spec["count"]])


def keyboard(seed,radius,cap,support,spec):
    rng = np.random.default_rng(seed)
    cfg = dict(offset=rng.uniform(-.001,.001),gap=rng.uniform(.004,.005),
               stiffness=rng.uniform(1300,1500))
    down = rng.uniform(46,54)
    def assemble(xml,keys):
        return support(mount(xml,keys,cfg,radius,cap))
    second = spec.get("start",1)==2
    p = Piano(60,101 if second else 91,PianoKeyParams(downweight_g=down),dt=DT,augment_xml=assemble)
    p.reset(0)
    assert abs(p.geometry[81 if second else 76].x_m)<1e-8
    return p,dict(seed=seed,down=down,yaw_mm=radius,cap_A=cap,**cfg,piece=spec,
                  score_sha256=hashlib.sha256(SCORE.read_text(encoding="utf-8-sig").encode()).hexdigest())


def release_audit(task,events,contacts):
    # Only a scheduled new occurrence of the same key can open a new window.
    late = []
    for e in events:
        if e["type"]!="key_off":
            continue
        off = e["time_s"]
        key = e["midi"]
        next_start = min((c.on-.19 for c in task if c.midi==key and c.on-.19>off),default=float("inf"))
        for a,b,name,geom in contacts:
            if geom.startswith(f"piano_key_{key}_") and b*DT>off+1e-9 and a*DT<next_start:
                late.append(dict(midi=key,off=off,start=a*DT,end=b*DT,geom=name))
    return late


JOIN = {"join":.007,"phrase":.010}
TRIM = {**dict.fromkeys(JOIN,-.043),"trim":-.027,"inset":-.043,"settle":-.018}
BRAKE = {**dict.fromkeys(TRIM,7.34),"brake":7.42,"check":7.37,"coast":7.47}
SWINGS = {**dict.fromkeys(BRAKE,.10),"arc":.20,"reach":.32,"glide":.10}


class Opening:
    def __init__(self,task,cal,spec):
        self.task,self.cal,self.spec = task,cal,spec
        self.ready,self.permissions,self.bias = set(),[],np.zeros(len(task))
        self.visual,self.abort = Tracker(),None
        self.last = np.zeros(18)

    def observe_packet(self,p):
        if self.visual.fault:
            return {}
        self.visual.fault = validate(p,self.visual.stamp)
        if self.visual.fault:
            return {}
        points = triangulate(p,self.cal)
        ms = p.receipt_ms
        self.visual.accept(ms,spots(p.views[0]))
        if self.visual.fault or ms-self.visual.stamp>45:
            self.visual.fault = self.visual.fault or "age"
            return {}
        for i,c in enumerate(self.task):
            dt = c.on-ms*.001
            if .10<=dt<=.49 and c.name in points:
                err = self.visual.points[c.name][0]-c.column
                gain = .0005 if c.name=="thumb" else -.0012
                bound = .016 if i>=8 and self.spec["policy"] in SWINGS else .05
                self.bias[i] = np.clip(self.bias[i]+gain*err,-bound,bound)
                if .14<=dt<=.21 and abs(err)<8 and i not in self.ready:
                    self.ready.add(i)
                    self.permissions.append([i,c.midi,ms,self.visual.stamp,err])
        return points

    def command(self,ms):
        t = ms*.001
        self.visual.tick(ms)
        a = np.zeros(18)
        a[:8:2] = -.05
        a[9:11] = [-.012,-.145]
        if self.visual.fault:
            if self.abort is None:
                self.abort = t
            a[[1,3,5,7,8,11,17]] = self.last[[1,3,5,7,8,11,17]]
            return self.last+(a-self.last)*ramp(t,self.abort,.075)
        policy = self.spec["policy"]
        shift = ramp(t,7.09,.38) if len(self.task)>8 else 0.
        a[11],a[17] = -.54*shift,.565*shift
        a[1:8:2] += np.array([.034,.028,.014,0.])*shift
        a[10] -= .035*shift
        if policy in SWINGS and len(self.task)>8:
            a[11] = -.64*ramp(t,7.025,.125)+.34*ramp(t,7.43,.17)-.14*ramp(t,7.91,.27)
            a[17] = -SWINGS[policy]*(ramp(t,7.29,.20)-ramp(t,7.49,.32))+.43*ramp(t,7.67,.32)
            a[1:8:2] = 0.
            a[10] += .035*shift
            if policy in BRAKE:
                a[11] = -.64*ramp(t,7.025,.125)+.235*ramp(t,7.43,.17)-.035*ramp(t,7.91,.27)
                a[17] = -.10*ramp(t,7.29,.12)+.53*ramp(t,BRAKE[policy],.31)
                a[10] -= .04*shift
                if policy in TRIM:
                    a[7] += TRIM[policy]*(ramp(t,7.58,.084)-ramp(t,7.89,.14))
            policy = "slow"
        for i,c in enumerate(self.task):
            u = t-c.on
            j = 8 if c.name=="thumb" else FLEX[c.name]+1
            a[j] += self.bias[i]*(1-ramp(u,.32,.4))
            if i not in self.ready:
                continue
            release = .06
            if self.spec["policy"] in JOIN:
                if c.name=="index":
                    u += .003
                if i>=8 and c.name in ("thumb","little"):
                    u -= JOIN[self.spec["policy"]]
                    release = .048
            if c.name=="thumb":
                pulse = ramp(u,-.131,.09)-ramp(u,release,.075)
                a[9] += .362*pulse
                a[10] += .785*pulse-.012*(ramp(u,.1,.05)-ramp(u,.19,.10))
                support = ramp(u,-.083,.067)-ramp(u,.072,.063)
            else:
                pulse = ramp(u,-.132,.11)
                a[FLEX[c.name]] += .074*(ramp(u,-.19,.09)-pulse)+.60*(pulse-ramp(u,release,.08))
                if c.name=="index" and policy!="first":
                    a[0] -= .024*(ramp(u,-.096,.025)-ramp(u,-.064,.023))
                    a[0] += .526*(ramp(u,-.135,.11)-ramp(u,-.132,.11))
                    strength = {"fill":.06,"light":.032,"ease":.0,"push":.1,"press":.15,"slow":.08,"dip":.04,"soft":.02}[policy]
                    if policy in ("slow","dip","soft"):
                        a[0] -= {"slow":.05,"dip":.075,"soft":.032}[policy]*(ramp(u,-.079,.022)-ramp(u,-.049,.02))
                    a[0] -= .60*(ramp(u,.05,.08)-ramp(u,.06,.08)) if policy in ("slow","dip","soft","push","press") else 0.
                    a[0] += strength*(ramp(u,-.040,.019)-ramp(u,-.010,.030))
                support = ramp(u,-.057,.055)-ramp(u,.07,.065)
                a[10] -= .045*(ramp(u,.115,.05)-ramp(u,.43,.15))
            a[[12,14,16]] += np.array([-.45,-.32,-.15])*support
        a[0] *= .88
        self.last = a.copy()
        return a


def simulate(job):
    from .route_screen import fixture
    from .reduced18_margin import trial
    from .reduced18_train import digest
    out,seed,base,delay,rail,count,policy,start = job
    spec = dict(count=count,policy=policy,start=start)
    row = trial(seed,"scale",900,42,.675,profile="screen",fixture=fixture("stage2",base),
                delay=delay,dual=True,lead=True,spacing=True,semantic="direct",routing=True,
                axis_caps=[.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)],
                inner="ssi",rail=rail,piece=spec)
    row["mode"] = "la_candeur_rh"
    names = {p.name:digest(p) for p in SCORE.parent.glob("*.py")}
    with (out/f"{seed}-m{start}-{base}-{delay}-{policy}-{count}.json").open("x") as f:
        json.dump(dict(rows=[row],sources=names),f,allow_nan=False,separators=(",",":"))
    return seed,policy,count,row["sustained"],row["faults"],len(row["events"])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--seed",nargs="+",type=int,required=True)
    parser.add_argument("--count",nargs="+",type=int,default=[8])
    parser.add_argument("--policy",nargs="+",default=["first"])
    parser.add_argument("--base",default="reference")
    parser.add_argument("--delay",default="20")
    parser.add_argument("--start",type=int,choices=[1,2],default=1)
    parser.add_argument("--rail",action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    jobs = [(args.out,s,args.base,args.delay,args.rail,n,w,args.start) for s in args.seed
            for n in args.count for w in args.policy]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(simulate,jobs):
            print(result,flush=True)
