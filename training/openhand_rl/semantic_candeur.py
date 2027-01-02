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
    start = spec.get("start",1)
    if start>=3 and spec.get("policy") not in RETURNS:
        raise ValueError("requires return policy")
    if start not in (1,2,3,4,5):
        raise ValueError("unsupported start")
    for bar in bars[start-1:2 if second else 8]:
        for event in bar["events"]:
            if event["pitch"]=="rest":
                continue
            n = midi(event["pitch"])
            finger = event["printed"] or event["inferred"]
            column = -83.+26.95*("CDEFGAB".index(event["pitch"][0])+7*(int(event["pitch"][-1])-5))
            if spec.get("centered"):
                column += 25*26.95/23.5
            if second:
                column -= 3*26.95
            eighth = 8*(bar["measure"]-start)+2*(event["beat"]-1)
            cues.append(Cue(n,FINGERS[finger-1],.55+.9*eighth,column))
    if spec.get("repeat"):
        full = spec["count"]==122 and spec.get("adaptive") and spec.get("centered")
        if start!=1 or spec.get("touch")!="paired" or not (full or 62<=spec["count"]<=69):
            raise ValueError("unsupported repeat configuration")
        from dataclasses import replace
        assert json.loads(SCORE.read_text(encoding="utf-8-sig"))["play_order"][:16]==list(range(1,9))*2
        cues.extend([replace(c,on=c.on+64*.9) for c in cues[:61 if full else 8]])
    if start!=2 and 8*(start-1)+spec["count"]>32 and spec.get("policy")!="lead":
        raise ValueError("m5-8 require lead")
    if spec.get("policy") not in RETURNS and spec["count"]>16:
        raise ValueError("requires return policy")
    if not 1<=spec["count"]<=len(cues):
        raise ValueError("opening only")
    return tuple(cues[:spec["count"]])


def keyboard(seed,radius,cap,support,spec,*,d5_g=None):
    rng = np.random.default_rng(seed)
    cfg = dict(offset=rng.uniform(-.001,.001),gap=rng.uniform(.004,.005),
               stiffness=rng.uniform(1300,1500))
    down = rng.uniform(46,54)
    left = spec.get('mirror',False)
    depth = {}
    def assemble(xml,keys):
        rig = support(mount(xml,keys,cfg,radius,cap))
        if "setback_mm" in spec:
            from .candeur_install import install
            rig = install(rig,spec["setback_mm"])
        if spec.get("pose"):
            from .candeur_depth import assemble as indexed
            rig,info = indexed(rig,spec["pose"])
            depth.update(info)
        if left:
            from .hand_mirror import reflect_rig
            rig = reflect_rig(rig)
        return rig
    second = spec.get("start",1)==2
    from .candeur_fan import SEGMENTS
    fan = spec.get("segment") in SEGMENTS
    opening_left = spec.get("segment") in ("lh1","lh12")
    score_left = fan or opening_left or spec.get("segment")=="lh17"
    if score_left and not left:
        raise ValueError("LH score needs reflected assembly")
    bounds = (36,67) if fan else (35,65) if opening_left else (45,76) if score_left else (33,64) if left else (60,101 if second else 91)
    override = None
    if d5_g is not None:
        if d5_g not in (46,50,54) or spec["segment"] not in ("index13","hold13"):
            raise ValueError("matched D5 fixtures only")
        override = {74:PianoKeyParams(downweight_g=d5_g)}
    p = Piano(*bounds,PianoKeyParams(downweight_g=down),dt=DT,augment_xml=assemble,per_key_params=override)
    if override:
        cfg["fixture_D5_g"] = d5_g
    p.reset(0)
    if depth:
        cfg["pose_fit"] = depth
    assert abs(p.geometry[52 if fan else 50 if opening_left else 60 if score_left else 48 if left else (81 if second else 76)].x_m)<1e-8
    source = SCORE.with_name("la_candeur_lh_v1.json") if score_left else SCORE
    return p,dict(seed=seed,down=down,yaw_mm=radius,cap_A=cap,**cfg,piece=spec,
                  score_sha256=hashlib.sha256(source.read_text(encoding="utf-8-sig").encode()).hexdigest())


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


RETURN_GAIN = {"lead":.23,"track":.23,"balance":.27,"gentle":.23,"level":.30}
FLAT = {**dict.fromkeys(RETURN_GAIN,.22),"left":.20,"line":.22,"land":.24}
FINE = {**FLAT,"low":.21,"mid":.23,"high":.25}
RETURNS = {**FINE,"reverse":.28,"veer":.36,"turn":.44}
JOIN = {**dict.fromkeys(RETURNS,.007),"join":.007,"phrase":.010}
TRIM = {**dict.fromkeys(JOIN,-.043),"trim":-.027,"inset":-.043,"settle":-.018}
BRAKE = {**dict.fromkeys(TRIM,7.34),"brake":7.42,"check":7.37,"coast":7.47}
SWINGS = {**dict.fromkeys(BRAKE,.10),"arc":.20,"reach":.32,"glide":.10}


# M7 dip before bottoming and optional smooth follow-through, relative to
# the existing little finger waveform. No measurements of key/contact state.
SLOW_A = {"paired":.040,"settleLeft":.040,"down":.06,"brisk":.10,"taper":.13,"float":.035}
CATCH = {**dict.fromkeys(SLOW_A,(.018,.025)),"quiet":(.035,.025),"glove":(.050,.040),"slide":(.018,.015)}
LAND = {**dict.fromkeys(CATCH,.026),"align":.026,"sense":.032,"nudge":.022}
SOFT_G = {**dict.fromkeys(LAND,.120),"paired":.122,"wide":.125,"long":.145,"early":.115}
BASS = {**dict.fromkeys(SOFT_G,.71),"lightG":.705,"lowG":.65,"mildG":.74}
TOUCH = {**dict.fromkeys(BASS,(.075,0.)),"settled":(.075,0.),"ease":(.040,0.),"deep":(.075,0.),"blend":(.065,.045),"load":(.025,.080)}


def c6_trim(u,shape):
    dip,load = TOUCH[shape]
    return (-dip*(ramp(u,-.109,.03)-ramp(u,-.070,.024))
            +load*(ramp(u,-.054,.021)-ramp(u,-.018,.034)))


class Approach:
    """Estimate a local timing bias from observed middle pad motion at B4."""
    def __init__(self):
        self.frames = {}
        self.advance = None

    def observe(self,points,stamp,receipt):
        if stamp not in (43740,43760) or not 0<=receipt-stamp<=45 or "middle" not in points:
            return
        z = float(points["middle"][2])*1000
        if not np.isfinite(z):
            return
        self.frames[stamp] = [receipt,z]
        if stamp==43760 and 43740 in self.frames:
            speed = (self.frames[43740][1]-z)/20  # mm/ms down
            # No reliable separation from free-flight samples alone. Use the
            # preceding attack as a local proxy, never a key event.
            weight = np.clip((z-38.5)/3.5,0.,1.) * np.clip((.34-speed)/.15,0.,1.)
            self.advance = float(.014*weight)

    def phase(self,u,thumb=False):
        # Advance the rising segment only. Resume the stock release clock.
        lead = self.advance
        if thumb:
            lead += .004*float(np.clip((lead-.010)/.004,0.,1.))
        return u+lead*(1-ramp(u,-.012,.052))


class Opening:
    def __init__(self,task,cal,spec):
        self.task,self.cal,self.spec = task,cal,spec
        self.approach = Approach() if spec.get("adaptive") else None
        self.second = Approach() if len(task)==122 else None
        self.ready,self.permissions,self.bias = set(),[],np.zeros(len(task))
        self.visual,self.abort = Tracker(),None
        self.last = np.zeros(18)
        self.history = {}
        self.brake = 0.
        self.landing = {}
        self.trim = 0.
        self.right_trim = 0.
        self.opposition = {}
        self.arrival = (48-8*(spec.get('start',1)-1))*900+550
        self.feedback = {}
        self.offset = 8*(spec.get("start",1)-1) if spec["policy"] in RETURNS else 0

    def origin(self,ms):
        # Score clock only. Trackers, permissions and motor state stay absolute.
        return 57600 if self.second and ms>=57600 else 0

    def written(self,i):
        return i%61 if self.second else i+self.offset

    def estimate_landing(self,points,stamp,receipt):
        # Three inactive fingers, camera-derived x only. Target white key centres in mm.
        relative = stamp-self.arrival-self.origin(stamp)
        if relative not in (-190,-150):
            return
        columns = {"index":-94.,"ring":-47.,"little":-23.5}
        if not all(name in points for name in columns):
            return
        x = float(np.median([1000*points[n][0]-goal for n,goal in columns.items()]))
        self.landing[stamp] = x
        if relative==-150 and stamp-40 in self.landing:
            velocity = (x-self.landing[stamp-40])/40
            predicted = x+velocity*50
            gain = LAND[self.spec["touch"]]
            self.trim = gain*float(np.clip((2-predicted)/4,0,1))
            self.feedback[stamp] = (receipt,x,velocity,predicted,self.trim)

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
        base = self.origin(self.visual.stamp)
        if self.approach:
            detector = self.second if base else self.approach
            detector.observe(points,self.visual.stamp-base,ms-base)
        if self.spec.get("touch") in LAND and len(self.task)+self.offset>48:
            self.estimate_landing(points,self.visual.stamp,ms)
        if (self.spec.get("touch")=="paired" and self.offset==0 and len(self.task)>11
                and self.visual.stamp==9300+base and all(n in points for n in ("middle","ring"))):
            # Two idle pads above A5 and B5 while preparing G5.
            dx = .5*(1000*(points["middle"][0]+points["ring"][0])-70.5-94)
            self.right_trim = float(np.clip((dx+2.5)*.0056,0,.030))
            self.feedback[9300+base] = (ms,dx,self.right_trim)
        if self.spec["policy"] in RETURNS and "little" in points:
            stamp = self.visual.stamp
            x = self.visual.points["little"][0]
            if stamp-base in (7540,14720) and stamp-40 in self.history and self.offset==0:
                velocity = (x-self.history[stamp-40])/40
                pred = x+velocity*(ms-stamp+40)
                if self.spec.get("centered"):
                    pred -= 25*26.95/23.5
                if stamp-base==7540:
                    self.brake = float(np.clip((pred-109)*.0025,0,.028))
                self.feedback[stamp] = (ms,x,velocity,pred)
            self.history = {k:v for k,v in self.history.items() if stamp-k<=40}
            self.history[stamp] = x
        for i,c in enumerate(self.task):
            dt = c.on-ms*.001
            if .10<=dt<=.49 and c.name in points:
                err = self.visual.points[c.name][0]-c.column
                gain = .0005 if c.name=="thumb" else -.0012
                bound = .016 if 8<=self.written(i)<16 and self.spec["policy"] in SWINGS else .05
                if self.spec["policy"] in FLAT and (c.midi==71 or (i and self.task[i-1].midi==71)):
                    bound = .012
                if self.spec["policy"] in ("track","lead") and self.written(i)==16:
                    bound = .022
                if 48<=self.written(i)<61:
                    bound = .015
                self.bias[i] = np.clip(self.bias[i]+gain*err,-bound,bound)
                if .14<=dt<=.21 and abs(err)<8 and i not in self.ready:
                    if self.spec.get("touch") in ("settleLeft","paired") and c.name=="thumb" and c.midi==77:
                        self.opposition[i] = float(np.clip(.004*(err-1.),0,.024))
                    self.ready.add(i)
                    self.permissions.append([i,c.midi,ms,self.visual.stamp,err])
        return points

    def command(self,ms):
        t = ms*.001
        base = self.origin(ms)
        clock = ms-base
        approach = self.second if base else self.approach
        self.visual.tick(ms)
        a = np.zeros(18)
        a[:8:2] = -.05
        a[9:11] = [-.012,-.145]
        if self.spec["policy"] in ("track","lead") and self.offset==0:
            for idx,stamp in ((8,7540),(16,14720)):
                if len(self.task)>idx and clock>stamp+45 and stamp+base not in self.feedback:
                    self.visual.fault = self.visual.fault or "missing_trajectory"
        if (self.spec.get("touch") in LAND and len(self.task)+self.offset>48
                and clock>self.arrival-105 and self.arrival-150+base not in self.feedback):
            self.visual.fault = self.visual.fault or "missing_trajectory"
        if (self.spec.get("touch")=="paired" and self.offset==0 and len(self.task)>11
                and clock>9345 and 9300+base not in self.feedback):
            self.visual.fault = self.visual.fault or "missing_trajectory"
        if approach and clock>43805 and approach.advance is None:
            self.visual.fault = self.visual.fault or "missing_approach"
        if self.visual.fault:
            if self.abort is None:
                self.abort = t
            a[[1,3,5,7,8,11,17]] = self.last[[1,3,5,7,8,11,17]]
            return self.last+(a-self.last)*ramp(t,self.abort,.075)
        absolute = t
        t = clock*.001
        policy = self.spec["policy"]
        moving = len(self.task)>8 and self.offset==0
        shift = ramp(t,7.09,.38) if moving else 0.
        a[11],a[17] = -.54*shift,.565*shift
        a[1:8:2] += np.array([.034,.028,.014,0.])*shift
        a[10] -= .035*shift
        if policy in SWINGS and moving:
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
        if self.spec["policy"] in RETURNS:
            policy = "slow"
            if moving:
                a[11] += self.right_trim*(ramp(t,9.36,.26)-ramp(t,14.14,.32))
                a[7] -= self.brake*(ramp(t,7.58,.066)-ramp(t,7.82,.14))
                if self.spec["policy"] in FINE:
                    a[17] += 5*self.brake*(ramp(t,7.58,.10)-ramp(t,7.80,.13))
                    a[7] += .7*self.brake*(ramp(t,7.70,.08)-ramp(t,7.82,.14))
                if len(self.task)>16:
                    v = t-7.2
                    a[11] += .64*ramp(v,7.025,.125)-.235*ramp(v,7.43,.17)+.035*ramp(v,7.91,.27)
                    a[17] += .10*ramp(v,7.29,.12)-.53*ramp(v,7.34,.31)
                    a[10] += .04*ramp(v,7.09,.38)
                    if self.spec["policy"] in FLAT:
                        a[11] -= .068*(ramp(v,7.03,.13)-ramp(v,7.52,.22))
                        a[10] -= .065*(ramp(v,7.06,.12)-ramp(v,7.68,.23))
                    if self.spec["policy"] in ("track","lead") and 14720+base in self.feedback:
                        correction = np.clip((25-self.feedback[14720+base][-1])*.002,-.010,.014)
                        a[7] += correction*(ramp(t,14.77,.080)-ramp(t,15.09,.14))
                    if self.spec["policy"]=="lead":
                        a[17] += .118*(ramp(t,14.505,.088)-ramp(t,14.675,.08))
                    a[7] += .043*(ramp(v,7.58,.084)-ramp(v,7.89,.14))
            for cue in self.task:
                if cue.midi==71 and cue.name=="index":
                    v = absolute-cue.on
                    if self.spec["policy"]=="lead":
                        a[8] += .031*(ramp(v,.49,.12)-ramp(v,.75,.11))
                        a[17] += .055*(ramp(v,-.50,.09)-ramp(v,-.23,.08))
                    amp = RETURNS[self.spec["policy"]]
                    k = .36 if self.spec["policy"] in FINE else .48
                    k = RETURN_GAIN.get(self.spec["policy"],k)
                    a[11] += amp*(ramp(v,-.72,.14)-(1+k)*ramp(v,-.24,.17)+k*ramp(v,.3,.24))
                    a[17] += .39*(ramp(v,-.55,.18)-ramp(v,-.14,.21))
                    a[10] -= .05*(ramp(v,-.66,.13)-ramp(v,.23,.14))
        if len(self.task)+self.offset>48:
            # Three white positions left. Hold the translated posture through the rest.
            v = t-(48-self.offset)*.9-.55
            a[11] += .64*ramp(v,-.725,.125)-.235*ramp(v,-.32,.17)+.035*ramp(v,.16,.27)
            a[17] += .10*ramp(v,-.46,.12)-.53*ramp(v,-.41,.31)
            a[10] -= .045*ramp(v,-.66,.38)
            if self.spec.get("centered"):
                a[11] -= .065*(ramp(v,-.72,.13)-ramp(v,-.23,.21))
            a[11] -= self.trim*ramp(v,-.10,.16)
            a[3] += .035*(ramp(v,-.17,.084)-ramp(v,.14,.14))
        if self.spec.get("repeat") and not base:
            # After m8 final release. Ease back to centre before the repeated m1.
            home = ramp(t,55.05,1.52)
            a[11] -= (.44-self.trim)*home
            a[17] += .43*home
            a[10] += .045*home
        for i,c in enumerate(self.task):
            if self.second and (i>=61)!=bool(base):
                continue
            u = absolute-c.on
            j = 8 if c.name=="thumb" else FLEX[c.name]+1
            a[j] += self.bias[i]*(1-ramp(u,.32,.4))
            if self.spec.get("touch") in SLOW_A and self.written(i) in (11,15):
                # Park unused digits inward during F5, before C6 preparation.
                park = ramp(u,-.43,.16)-ramp(u,.21,.16)
                a[7] -= .023*park
                a[5] -= .011*park
            if i not in self.ready:
                continue
            if approach and self.written(i) in (49,55,56,60):
                u = approach.phase(u,c.name=='thumb')
            release = .06
            if self.spec["policy"] in JOIN:
                if c.name=="index":
                    u += .003
                if 8<=self.written(i)<16 and c.name in ("thumb","little"):
                    u -= JOIN[self.spec["policy"]]
                    release = .048
            if self.spec.get("touch") in ("settled",*BASS):
                if c.midi==84:
                    release += .004
                elif c.name in ("middle","little"):
                    release -= .006
            if self.spec.get("touch") in ("align",*CATCH):
                if c.midi==69 and self.spec.get("touch")=="paired":
                    u += .006
                    release += .006
                if self.written(i)==48:
                    u -= .006
                elif c.midi==71 and c.name=="middle" and self.spec["touch"] in CATCH:
                    u -= .006
                if c.name=="thumb" and self.written(i) in (21,29):
                    release -= .003
            if c.name=="thumb":
                if i in self.opposition:
                    a[8] += self.opposition[i]*(ramp(u,-.14,.09)-ramp(u,.19,.14))
                amplitude = .785
                if c.midi==67 and self.spec.get("touch") in BASS:
                    amplitude = BASS[self.spec["touch"]]
                    u -= .010
                    release = .047 if self.spec.get("touch") in LAND else .045
                width = SOFT_G.get(self.spec.get("touch"),.09) if c.midi==67 else .09
                pulse = ramp(u,-.041-width,width)-ramp(u,release,.075)
                a[9] += .362*pulse
                a[10] += amplitude*pulse-.012*(ramp(u,.1,.05)-ramp(u,.19,.10))
                support = ramp(u,-.083,.067)-ramp(u,.072,.063)
            else:
                pulse = ramp(u,-.132,.11)
                a[FLEX[c.name]] += .074*(ramp(u,-.19,.09)-pulse)+.60*(pulse-ramp(u,release,.08))
                if c.midi==84 and c.name=="little" and self.spec.get("touch"):
                    a[6] += c6_trim(u,self.spec["touch"])
                if self.written(i)==48 and self.spec.get("touch") in CATCH:
                    a[2] -= .034*(ramp(u,-.101,.025)-ramp(u,-.073,.025))
                if c.name=="index" and policy!="first":
                    a[0] -= .024*(ramp(u,-.096,.025)-ramp(u,-.064,.023))
                    a[0] += .526*(ramp(u,-.135,.11)-ramp(u,-.132,.11))
                    strength = {"fill":.06,"light":.032,"ease":.0,"push":.1,"press":.15,"slow":.08,"dip":.04,"soft":.02}[policy]
                    if policy in ("slow","dip","soft"):
                        a[0] -= {"slow":.05,"dip":.075,"soft":.032}[policy]*(ramp(u,-.079,.022)-ramp(u,-.049,.02))
                    a[0] -= .60*(ramp(u,.05,.08)-ramp(u,.06,.08)) if policy in ("slow","dip","soft","push","press") else 0.
                    if c.midi==69 and self.spec.get("touch") in ("align",*CATCH):
                        depth,strength = CATCH.get(self.spec["touch"],(.025,.065))
                        if self.spec["touch"] in SLOW_A:
                            a[0] -= SLOW_A[self.spec["touch"]]*(ramp(u,-.061,.019)-ramp(u,-.031,.025))
                        a[0] -= depth*(ramp(u,-.092,.021)-ramp(u,-.061,.018))
                    a[0] += strength*(ramp(u,-.040,.019)-ramp(u,-.010,.030))
                support = ramp(u,-.057,.055)-ramp(u,.07,.065)
                a[10] -= .045*(ramp(u,.115,.05)-ramp(u,.43,.15))
            a[[12,14,16]] += np.array([-.45,-.32,-.15])*support
        a[0] *= .88
        self.last = a.copy()
        return a


def capture_or_missing(pipe,renderer,d,opt,ms,config):
    """Reject the entire exposure if the calibrated ray ROI cannot cover it."""
    try:
        return pipe.capture(renderer,d,opt,ms)
    except ValueError as error:
        if str(error)!="outside calibrated marker size envelope":
            raise
        from .semantic_views import Feature,View,VIEWS,LABELS
        config.setdefault("invalid_envelope_ms",[]).append(ms)
        return tuple(View(v,ms,tuple(Feature(n,"missing") for n in LABELS)) for v in VIEWS)


def simulate(job):
    from .route_screen import fixture
    from .reduced18_margin import trial
    from .reduced18_train import digest
    out,seed,base,delay,rail,count,policy,start,setback,touch,centered,repeat,adaptive = job
    spec = dict(count=count,policy=policy,start=start)
    if adaptive:
        if start!=1 or touch!="paired" or not centered or count<50:
            raise ValueError("adaptive needs the centered paired full approach")
        spec["adaptive"] = True
    if setback is not None:
        spec["setback_mm"] = setback
    if repeat:
        spec["repeat"] = True
    if centered:
        spec["centered"] = True
    if touch:
        spec["touch"] = touch
    row = trial(seed,"scale",900,42,.675,profile="screen",fixture=fixture("stage2",base),
                delay=delay,dual=True,lead=True,spacing=True,semantic="direct",routing=True,
                axis_caps=[.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)],
                inner="ssi",rail=rail,piece=spec)
    row["mode"] = "la_candeur_rh"
    names = {p.name:digest(p) for p in SCORE.parent.glob("*.py")}
    tag = "" if setback is None else f"sb{setback:g}-"
    if touch:
        tag += touch+"-"
    with (out/f"{tag}{seed}-m{start}-{base}-{delay}-{policy}-{count}.json").open("x") as f:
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
    parser.add_argument("--start",type=int,choices=[1,2,3,4,5],default=1)
    parser.add_argument("--setback-mm",nargs="+",type=float,default=[None])
    parser.add_argument("--touch",nargs="+",choices=["stock",*TOUCH],default=["stock"])
    parser.add_argument("--centered",action="store_true")
    parser.add_argument("--repeat",action="store_true")
    parser.add_argument("--adaptive",action="store_true")
    parser.add_argument("--rail",action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    jobs = [(args.out,s,args.base,args.delay,args.rail,n,w,args.start,b,None if shape=="stock" else shape,args.centered,args.repeat,args.adaptive)
            for shape in args.touch for b in args.setback_mm for s in args.seed
            for n in args.count for w in args.policy]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(simulate,jobs):
            print(result,flush=True)
