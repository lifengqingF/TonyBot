"""Right hand, bars 9–12. Absolute score clock and grouped current requests."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import groupby
import json
from pathlib import Path
import numpy as np
from . import candeur_voices as voices, candeur_depth as depth
from .semantic_candeur import Opening,SCORE,FINGERS,midi,Cue,FLEX,ramp


@dataclass(frozen=True)
class Attack(Cue):
    hold: float
    bar: int


LH_SCORE = SCORE.with_name("la_candeur_lh_v1.json")


def left17():
    from .piano import piano_geometry
    # One fixed installation. Physical C4 at the centre, E4 to its right.
    keys = {k.midi:k for k in piano_geometry(45,76)}
    bar = json.loads(LH_SCORE.read_text(encoding="utf8"))["bars"][16]
    notes,rest = bar["events"][:2],bar["events"][2]
    if bar["measure"]!=17 or rest["pitch"]!="rest" or rest["beat"]!=3 or rest["duration8"]!=4:
        raise ValueError("unexpected second ending")
    actions = []
    for event in notes:
        key = midi(event["pitch"])
        x = keys[key].x_m*1000
        # Canonical projected column relative to the surveyed centre white key.
        column = -83+26.95*((25-x)/23.5+2)
        digit = FINGERS[(event["printed"] or event["inferred"])-1]
        actions.append(Attack(key,digit,1.35+1.8*(event["beat"]-1),column,
                              .9*event["duration8"],17))
    return tuple(sorted(actions,key=lambda c:c.column))


def triads(count):
    from .candeur_clock import shared
    from .piano import piano_geometry
    keys = {k.midi:k.x_m*1000 for k in piano_geometry(35,65)}
    rows = [row for row in shared()["hands"]["LH"] if row["slot"]<=count]
    return tuple(Attack(midi(row["pitch"]),FINGERS[row["digit"]-1],1.35+.9*row["start8"],
                        -83+26.95*((25-keys[midi(row["pitch"])])/23.5+2),
                        .9*(row["end8"]-row["start8"]),row["measure"]) for row in rows)


def plan(spec):
    if spec["segment"] in ("entry13","bar13","index13","hold13"):
        from dataclasses import replace
        if spec.get("pose")!="long" or spec["shape"] not in voices.ENTRY13:
            raise ValueError("fixed long transmission required")
        if spec["segment"] in ("index13","hold13"):
            if spec["shape"] not in voices.FRONT:
                raise ValueError("front approach required")
            cues = voices.score()
            return tuple(replace(cues[i],on=cues[i].on+3.65)
                         for i in ((2,) if spec["segment"]=="index13" else (0,2)))
        return tuple(replace(c,on=c.on+3.65) for c in voices.score()[:2 if spec["segment"]=="entry13" else 8])
    if spec["segment"] in depth.SEGMENTS or spec["segment"]=="voices":
        if spec["shape"] not in voices.VOICES:
            raise ValueError("choose an isolated two-voice profile")
        if spec["segment"] in depth.SEGMENTS:
            from dataclasses import replace
            cue = voices.score()[depth.SEGMENTS[spec["segment"]]]
            return (replace(cue,on=5. if spec["segment"]=="probe" else 1.35),)
        return voices.score()
    if spec.get("shape") in voices.VOICES:
        raise ValueError("voice profiles require bar 13")
    from . import candeur_fan
    if spec["segment"] in candeur_fan.SEGMENTS:
        return candeur_fan.plan(spec["segment"])
    if spec["segment"] in ("lh1","lh12"):
        return triads(1 if spec["segment"]=="lh1" else 2)
    if spec["segment"]=="lh17":
        return left17()
    bars = json.loads(SCORE.read_text(encoding="utf-8-sig"))["bars"]
    first,last = {"chord":(10,10),"line":(9,9),"phrase":(9,12)}[spec["segment"]]
    cues = []
    for bar in bars[first-1:last]:
        for event in bar["events"]:
            pitch = event["pitch"]
            finger = event["printed"] or event["inferred"]
            column = -83+26.95*("CDEFGAB".index(pitch[0])+7*(int(pitch[-1])-5)+25/23.5)
            eighth = 8*(bar["measure"]-first)+2*(event["beat"]-1)
            cues.append(Attack(midi(pitch),FINGERS[finger-1],1.35+.9*eighth,
                               column,.9*event["duration8"],bar["measure"]))
    return tuple(cues)


def groups(task):
    for _,items in groupby(enumerate(task),key=lambda pair:pair[1].on):
        yield tuple(items)


def audit(task,events,bad):
    """Only within a written chord may physical event order differ."""
    used = set()
    rows = []
    for group in groups(task):
        times = []
        for i,c in group:
            stamps = []
            for kind,goal in (("key_on",c.on),("key_off",c.on+c.hold)):
                matches = [(j,e["time_s"]) for j,e in enumerate(events) if j not in used
                           and e["midi"]==c.midi and e["type"]==kind and abs(e["time_s"]-goal)<.4]
                if len(matches)!=1:
                    bad.add("sequence")
                    break
                j,t = matches[0]
                used.add(j)
                stamps.append(t)
                if abs(t-goal)>.02000001:
                    bad.add("timing")
            if len(stamps)==2:
                a,b = stamps
                times.append(stamps)
                if abs(b-a-c.hold)>.02000001:
                    bad.add("hold")
                rows.append(dict(index=i,key=c.midi,on_ms=1000*(a-c.on),
                                 off_ms=1000*(b-c.on-c.hold),hold_ms=1000*(b-a)))
        if len(times)>1 and np.max(np.ptp(times,axis=0))>.02000001:
            bad.add("synchrony")
    if len(used)!=len(events):
        bad.add("sequence")
    return rows


# yaw, chord elbow support, index / ring phase lead, plateau relief
SHAPES = {"stock":(.147,.32,0.,0.,0.),"seat":(.134,.46,.008,-.006,.045),
          "ease":(.134,.40,.009,-.006,.070),"firm":(.134,.49,.006,-.004,0.),
          "level":(.134,.32,.012,-.006,.055)}


# current rise width and timing at its end, s
GLIDE = {"arc":(.15,-.004),"soft":(.17,.006),"press":(.14,-.015),
         "even":(.11,-.022),"low":(.13,-.002)}
BALANCE = {"dual":(.15,-.021,.04),"dual2":(.16,-.021,.03),"dual3":(.15,-.012,.06),
           "dual4":(.13,-.016,.04),"dual5":(.17,-.014,.05)}
STAGE = {"pad1":.16,"pad2":.21,"pad3":.26,"pad4":.31,"pad5":.36}
BOOST = {"push1":(.020,.025),"push2":(.040,.045),"push3":(.060,.065),
         "push4":(.085,.09),"push5":(.11,.11)}
ADVANCE = {"cue1":.035,"cue2":.043,"cue3":.050}
# Single-note transition delay, thumb load and sustained flex reduction.
LINE = {"song1":(.018,.71,.06),"song2":(.024,.68,.10),
        "song3":(.026,.65,.14),"song4":(.022,.74,.08)}
SHARED = {"set1":(.025,.015,.025),"set2":(.030,.010,.045),
          "set3":(.035,.005,.065),"set4":(.025,.020,.085)}
REACH = {"reach1":(.025,.030),"reach2":(.030,.035),"reach3":(.036,.04)}
# Late paired force additions, after the first deceleration.
TRANSFER = {"pass1":.025,"pass2":.045,"pass3":.065}
# The isolated approach begins from rest. In the phrase B4 still loads the arm.
FINAL = "written"
TRANSFER[FINAL] = .020
REACH.update(dict.fromkeys(TRANSFER,(.036,.040)))
SHARED.update(dict.fromkeys(REACH,(.025,.015,.035)))
LINE.update(dict.fromkeys(SHARED,(.026,.65,.14)))
ADVANCE.update(dict.fromkeys(LINE,.050))
BOOST.update(dict.fromkeys(ADVANCE,(.020,.025)))
BOOST.update({k:v[:2] for k,v in SHARED.items()})
STAGE.update(dict.fromkeys(BOOST,.27))
BALANCE.update(dict.fromkeys(STAGE,(.145,-.012,.035)))
GLIDE.update({k:v[:2] for k,v in BALANCE.items()})
SHAPES.update(dict.fromkeys(GLIDE,(.134,.38,0.,0.,.060)))


# Posture correction (M5), F5 approach dip (M7), thumb dip (M11),
# isolated late load and isolated early ring softening. All in amperes.
HANDOFF = {"lift":(.045,.045,.016,.012,.012),
           "yield":(.075,.075,.030,.020,.024),
           "float":(.10,.105,.045,.030,.036)}


# Arrival support relief, thumb approach advance, release adjustment and
# extra onset lead on a dyad from rest. Time parameters are seconds.
EASE = {"glide":(.035,.004,.003,.010),"drift":(.065,.006,.002,.015),
        "brake":(.100,.008,.001,.020)}
# Wrist assistance for closing the loaded transfer, plus optically
# conditioned index follow-through on isolated chords.
PROBE = {"p1":(.15,.035),"p2":(.20,.055),"p3":(.25,.075)}
# Slow the pad approaches at constant pulse centre, seconds.
SLEW = {"curve1":(.010,.012),"curve2":(.020,.024),"curve3":(.030,.036)}
# Advance thumb approach alone, without moving release or score clocks.
LEAD = {"lead1":(.014,.20),"lead2":(.019,.25),"lead3":(.024,.30),
        "handoff":(.024,.20)}
# M1 isolated rise, M1 and M7 early deceleration in A.
SURVEY = {"ref1":(.045,.022,.020),"ref2":(.065,.040,.036),"ref3":(.085,.058,.052)}
# Early isolated preload before the optical approach trim.
PRELOAD = {"guide1":.016,"guide2":.032,"guide3":.048}
# M1 approach reduction, M5 ring loading addition, abort M11 lift (A).
RIGID = {"rigid":(0.,0.,0.),"relay":(.016,.016,.060),"return":(.030,.025,.085)}
# Native 640x320 survey with unchanged optical axes and reduced finger views.
FINE_FRAME = {"fine":(.030,.025,.060)}
# M7 braking magnitude, M1 pickup just before expected note-on (A).
SETTLE = {"coast":(.018,0.),"catch":(.018,.028),"float7":(.035,.045)}
# Additional early deceleration before the index lands, then restore loading.
ENTRY = {"soft1":.012,"soft2":.026,"soft3":.040,"soft4":.055}
ENTRY.update({"early1":-.009,"early2":-.018,"early3":-.027})
SETTLE.update(dict.fromkeys(ENTRY,(.018,.028)))
# At most 32 ms more lead on later thumb, index and ring approaches.
PHASE = {"phase1":(.022,.020,.009),"phase2":(.030,.027,.014)}
PRESS = {"assist1":.05,"assist2":.10,"assist3":.15}
PHASE.update(dict.fromkeys(PRESS,(.016,.014,.008)))
LOAD = {"load1":.055,"load2":.092,"load3":.118}
LOAD["tail5"] = LOAD["load2"]
LANDING = {"even1":(.015,.022),"even2":(.030,.044),"even3":(.045,.066),"even4":(-.025,.040)}
LANDING.update({"ease1":(-.048,.02),"ease2":(-.064,.04),
                "ease3":(-.080,.060),"ease4":(-.050,-.012)})
# Ring needs earlier reloading than index. Scale the late part from
# observed index descent relative to the surveyed plane at -45 ms.
RECOVER = {"seat1":(.040,.040),"seat2":(.075,.065),"seat3":(.095,.085)}
RING_RATIO = {"split1":.30,"split2":.55,"split3":.78}
RING_RATIO.update({"taper1":.70,"taper2":.78})
RECOVER.update(dict.fromkeys(RING_RATIO,RECOVER["seat2"]))
RECOVER.update({"taper1":(.075,.093),"taper2":(.075,.095)})
LANDING.update(dict.fromkeys(RECOVER,(-.068,.047)))
LOAD.update(dict.fromkeys(LANDING,LOAD["tail5"]))
PHASE.update(dict.fromkeys(LOAD,(0.,0.,0.)))
ENTRY.update(dict.fromkeys(PHASE,ENTRY["early2"]))
SETTLE.update(dict.fromkeys(PHASE,SETTLE["early2"]))
FINE_FRAME.update(dict.fromkeys(SETTLE,FINE_FRAME["fine"]))
from .candeur_fan import PROFILES as FAN
FINE_FRAME.update(dict.fromkeys(FAN,FINE_FRAME["fine"]))
RIGID.update(FINE_FRAME)
PRELOAD.update(dict.fromkeys(RIGID,.032))
SURVEY.update(dict.fromkeys(PRELOAD,(.085,.040,.036)))
LEAD.update(dict.fromkeys(SURVEY,(.024,1.)))
SLEW.update(dict.fromkeys(LEAD,(.020,.024)))
PROBE.update(dict.fromkeys(SLEW,(.100,.075)))
EASE.update({k:(v[0],.008,.001,.015) for k,v in PROBE.items()})
HANDOFF.update(dict.fromkeys(EASE,(.033,.039,.028,.010,.013)))


def settle_gain(samples):
    """Estimate speed from three pre-touch exposures, with bounded authority."""
    if set(samples)!={-210,-190,-170}:
        return None
    age,index,ring = np.asarray([samples[k] for k in (-210,-190,-170)]).T
    if not np.isfinite([age,index,ring]).all() or min(age)<0 or max(age)>45:
        return None
    speed = np.array([(h[0]-h[2])/40 for h in (index,ring)])
    if min(speed)<0 or max(speed)>.45:
        return None
    return np.clip(1+(speed-[.095,.22])*(1.5-age[-1]*.01),.75,1.25).tolist()


def approach_gain(samples):
    if set(samples)!={-30,-10,10}:
        return None
    age,h = np.asarray([samples[k] for k in (-30,-10,10)]).T
    if not np.isfinite([age,h]).all() or min(age)<0 or max(age)>45:
        return None
    speed = (h[-1]-h[0])/40
    if not -.25<=speed<=0 or abs(h[1]-h.mean())>1.5:
        return None
    # Estimate height at +10 ms using exposure time. Older packets add deadband.
    return float(np.clip((h.mean()+20*speed-38.2-.005*max(age))/1.55,0,1))


class Duet(Opening):
    def __init__(self,task,cal,spec):
        self.ring_ratio = RING_RATIO.get(spec['shape'],1.)
        self.recover = RECOVER.get(spec["shape"])
        self.landing_gain = LANDING.get(spec["shape"]) if len(task)==2 else None
        self.descent = {}
        self.scale_pair = None
        self.ring_delay = .005 if (spec["shape"]=="tail5" or self.landing_gain) and len(task)==2 else 0.
        self.loading = LOAD.get(spec["shape"],0.)
        self.fan_shape = spec["shape"]
        self.press = PRESS.get(spec["shape"],0.)
        self.phase = PHASE.get(spec["shape"]) if len(task)==20 else None
        self.trend = {}
        self.advance = None
        self.entry = ENTRY.get(spec["shape"],0.)
        self.settle = SETTLE.get(spec["shape"])
        self.frame_gains = RIGID.get(spec["shape"])
        self.preload = PRELOAD.get(spec["shape"])
        self.survey = SURVEY.get(spec["shape"])
        self.reference = None
        self.sidecar = None
        if self.survey:
            from .candeur_reference import Approach
            self.reference = Approach(task,self.frame_gains is not None,2 if spec["shape"] in FINE_FRAME else 1)
        self.lead = LEAD.get(spec["shape"])
        self.slew = SLEW.get(spec["shape"])
        self.probe = PROBE.get(spec["shape"])
        self.ease = EASE.get(spec["shape"])
        self.transfer = HANDOFF.get(spec["shape"])
        self.samples = {}
        self.motion = None
        if self.transfer:
            spec = dict(spec,shape=FINAL)
        super().__init__(task,cal,spec)
        self.groups = tuple(groups(task))
        from .candeur_fan import SEGMENTS,Fan
        self.fan = None
        if spec["segment"] in SEGMENTS:
            self.fan = Fan(self,self.fan_shape)

    def observe_packet(self,p):
        points = super().observe_packet(p)
        if (self.spec["segment"] in ("voices","entry13","bar13","index13","hold13") or self.spec["segment"] in depth.SEGMENTS) and not self.visual.fault:
            voices.observe(self,p,points)
            return points
        # Require both fingers in the same accepted exposure.
        for group in self.groups:
            ids = {i for i,_ in group}
            if self.ready & ids and not ids<=self.ready:
                self.ready -= ids
                self.permissions[:] = [x for x in self.permissions if x[0] not in ids]
            if self.spec["shape"] in GLIDE and len(group)==2 and ids<=self.ready:
                for i,c in group:
                    u = p.receipt_ms*.001-c.on
                    if -.14<u<c.hold-.12 and c.name in points:
                        err = self.visual.points[c.name][0]-c.column
                        self.bias[i] = float(np.clip(self.bias[i]-.00025*err,-.030,.030))
        if self.spec["shape"] in SHARED:
            shape = self.spec["shape"]
            for i,c in enumerate(self.task):
                limit = .016
                if shape in REACH and c.name in ("little","thumb"):
                    limit = REACH[shape][int(c.name=="thumb")]
                if shape in TRANSFER and c.hold>1 and i>=8:
                    limit = .044 if shape==FINAL else .032
                self.bias[i] = min(limit,max(-limit,self.bias[i]))
        if self.fan and not self.visual.fault:
            self.fan.observe(self,p,points)
            return points
        if self.reference and not self.visual.fault:
            if not self.reference.observe(p,points,self.cal,self.sidecar):
                self.visual.fault = "survey"
        if self.landing_gain and not self.visual.fault:
            stamp = p.views[0].capture_ms
            delta = stamp-round(self.task[0].on*1000)
            if delta in (-210,-190,-170):
                names = ("index","ring")
                if all(n in points and sum(any(f.label==n and f.status=="visible" and f.confidence>=.5
                      for f in v.features) for v in p.views)>=2 for n in names):
                    self.descent[delta] = [p.receipt_ms-stamp,*[float(points[n][2]*1000) for n in names]]
                if delta==-170:
                    self.scale_pair = settle_gain(self.descent)
        if self.phase and not self.visual.fault:
            # First single attack calibrates later motion, without detecting key state.
            first = round(self.task[0].on*1000)
            dt = p.views[0].capture_ms-first
            if dt in (-30,-10,10):
                name = self.task[0].name
                valid = sum(any(f.label==name and f.status=="visible" and f.confidence>=.5
                                for f in v.features) for v in p.views)
                if name in points and valid>=2:
                    self.trend[dt] = (p.receipt_ms-first-dt,float(points[name][2]*1000))
                if dt==10:
                    self.advance = approach_gain(self.trend)
        if not self.reference and self.probe and not self.visual.fault and len(self.task)==2:
            stamp = self.visual.stamp
            if stamp in (1240,1260) and all(k in points for k in ("index","middle")):
                delta = 1000*(points["index"][2]-points["middle"][2])
                self.samples[stamp] = [p.receipt_ms,float(delta)]
                if stamp==1260 and 1240 in self.samples:
                    mean = .5*(delta+self.samples[1240][1])
                    self.motion = float(np.clip((mean+21.8)/.85,0.,1.))
                    if self.lead:
                        self.motion = min(1.,self.motion/self.lead[1])
        if not self.reference and self.transfer and not self.visual.fault and len(self.task)==20:
            stamp = self.visual.stamp
            edge = round(self.task[10].on*1000)
            if stamp-edge in (-150,-110) and all(k in points for k in ("little","middle","ring")):
                h = 1000*(points["little"][2]-points["middle"][2])
                span = 1000*(points["little"][2]-points["ring"][2])
                self.samples[stamp] = [p.receipt_ms,float(h),float(span)]
                if stamp==edge-110 and stamp-40 in self.samples:
                    speed = (self.samples[stamp-40][1]-h)/40
                    self.motion = float(np.clip((speed-.025)*4+(span-38)*.04,-.20,.20))
        return points

    def command(self,ms):
        self.visual.tick(ms)
        if self.fan:
            for c in self.task:
                goal = round(c.on*1000)
                if ms>=goal-204 and str(goal)+c.name not in self.fan.estimates:
                    self.visual.fault = self.visual.fault or "missing_pad"
        if self.reference and any(ms>=t and i not in self.reference.estimates
                                  for i,t in self.reference.deadlines.items()):
            self.visual.fault = self.visual.fault or "missing_survey"
        if not self.reference and self.probe and len(self.task)==2 and ms>1305 and self.motion is None:
            self.visual.fault = self.visual.fault or "missing_transfer"
        if not self.reference and self.transfer and len(self.task)==20 and ms>round(self.task[10].on*1000)-65 and self.motion is None:
            self.visual.fault = self.visual.fault or "missing_transfer"
        if self.landing_gain and ms>=round(self.task[0].on*1000)-124 and self.scale_pair is None:
            self.visual.fault = self.visual.fault or "missing_descent"
        if self.phase and ms>=round(self.task[0].on*1000)+56 and self.advance is None:
            self.visual.fault = self.visual.fault or "missing_phase"
        t = ms*.001
        for group in self.groups:
            if t>group[0][1].on-.14 and any(i not in self.ready for i,_ in group):
                self.visual.fault = self.visual.fault or "unready"
        if self.visual.fault:
            if self.fan_shape in voices.recovery.CASES and self.spec["segment"]=="entry13":
                return voices.recovery.withdraw(self,t)
            if self.fan_shape in voices.FRONT:
                return voices.unload(self,t)
            halt = super().command(ms)
            if self.frame_gains:
                halt[10] -= self.frame_gains[2]*ramp(t,self.abort,.075)
            return halt
        if (self.spec["segment"] in ("voices","entry13","bar13","index13","hold13") or self.spec["segment"] in depth.SEGMENTS):
            self.last = voices.currents(self,t)
            return self.last
        if self.fan:
            return self.fan.command(self,ms)
        a = np.zeros(18)
        a[:8:2] = -.05
        a[9:11] = [-.012,-.145]
        shift = ramp(t,114.49 if self.spec["segment"] in ("bridge","complete") else .09,.62)
        yaw,elbow,index,ring,relief = SHAPES[self.spec["shape"]]
        a[11],a[17] = yaw*shift,-.143*shift
        supports = []
        boost_pair = TRANSFER.get(self.spec["shape"],0.)
        written = self.spec["shape"]==FINAL
        line = LINE.get(self.spec["shape"])
        balance = BALANCE.get(self.spec["shape"])
        extra = 0.
        for group in self.groups:
            for i,c in group:
                u = t-c.on
                tail = u-(c.hold-.16)
                j = 8 if c.name=="thumb" else FLEX[c.name]+1
                a[j] += self.bias[i]*(1-ramp(tail,.32,.4))
                if i not in self.ready:
                    continue
                if self.settle and len(self.task)==20:
                    coast,pickup = self.settle
                    if i==10 and c.name=="little":
                        a[6] -= coast*(ramp(u,-.114,.034)-ramp(u,-.068,.043))
                    if c.hold>1 and c.name=="index":
                        a[0] -= self.entry*(ramp(u,-.139,.040)-ramp(u,-.095,.045))
                        a[0] += pickup*(ramp(u,-.046,.022)-ramp(u,-.004,.046))
                if self.frame_gains and len(self.task)==20 and c.hold>1:
                    dip,load,_ = self.frame_gains
                    # Both earlier C5 observations must already have passed.
                    recent = [self.reference.estimates[k] for k in (i-i%2-6,i-i%2-2)
                              if k in self.reference.estimates]
                    if len(recent)==2:
                        trend = sum(x["trim"]/(1+x["error"]) for x in recent)
                        scale = 1+max(-.15,min(.15,trend))
                        if c.name=="index":
                            a[0] -= dip*scale*(ramp(u,-.115,.040)-ramp(u,-.063,.045))
                        if c.name=="ring":
                            a[4] += load*scale*(ramp(u,-.048,.036)-ramp(u,.028,.080))
                if self.reference:
                    if self.preload and len(self.task)==2 and c.name=="index":
                        a[0] += self.preload*(ramp(u,-.075,.035)-ramp(u,-.040,.030))
                    if i in self.reference.estimates:
                        trim = self.reference.estimates[i]["trim"]
                        if len(self.task)==2:
                            a[0] += (self.survey[0]+.025*trim)*(ramp(u,-.044,.032)-ramp(u,.020,.075))
                        else:
                            a[FLEX[c.name]] -= (.012-.010*trim)*(ramp(u,-.044,.019)-ramp(u,-.017,.032))
                    if c.hold==.9 and (c.name=="index" or i==10):
                        a[FLEX[c.name]] -= self.survey[1+int(i==10)]*(ramp(u,-.094,.033)-ramp(u,-.047,.046))
                if self.transfer:
                    brake,dip,thumb,late,soften = self.transfer
                    if self.lead and c.name=="thumb":
                        u += self.lead[0]
                    if self.lead and c.name=="ring" and i>=8:
                        a[4] += .008*(ramp(u,-.046,.035)-ramp(u,.04,.06))
                    if self.ease:
                        relief_A,lead,release_lag,rest_lead = self.ease
                        if c.name=="thumb":
                            u += lead
                            if i in (7,17):
                                tail -= release_lag
                        if c.hold>1 and i<8:
                            if self.probe and self.motion is not None and c.name=="index":
                                a[0] += self.motion*self.probe[1]*(ramp(u,-.044,.032)-ramp(u,.020,.075))
                            u += rest_lead
                            if c.name=="index":
                                a[0] -= .018*(ramp(u,-.113,.05)-ramp(u,-.056,.05))
                        if c.name=="ring" and i>=8:
                            a[4] += .008*(ramp(u,-.042,.035)-ramp(u,.040,.06))
                    if c.name=="ring":
                        a[4] += brake*(ramp(tail,.119,.045)-ramp(tail,.200,.105))
                        if i>=8:
                            tail -= .005
                    if c.name=="index" and c.hold>1:
                        tail -= .002
                    if c.name=="little" and i==10:
                        a[6] -= dip*(ramp(u,-.104,.036)-ramp(u,-.048,.041))
                        if self.motion is not None:
                            a[6] -= self.motion*dip*(ramp(u,-.064,.023)-ramp(u,-.032,.029))
                    if c.name=="thumb":
                        a[10] -= thumb*(ramp(u,-.092,.035)-ramp(u,-.042,.032))
                    if c.hold>1 and i<8:
                        if c.name=="ring":
                            a[4] -= soften*(ramp(u,-.121,.044)-ramp(u,-.074,.039))
                        a[9 if c.name=="thumb" else FLEX[c.name]] += late*(ramp(u,-.032,.041)-ramp(u,.042,.080))
                if self.phase and self.advance is not None:
                    if c.name=="thumb":
                        u += self.advance*self.phase[0]
                    elif len(group)==2:
                        u += self.advance*self.phase[1 if c.name=="index" else 2]
                if len(group)==1 and line:
                    u -= line[0]*(.5 if c.name=="index" or i==0 else 1.)
                    if boost_pair and c.name=="thumb":
                        u += .002 if written else .006
                        a[10] -= (.016 if written else .025)*(ramp(u,-.095,.05)-ramp(u,.01,.07))
                    if c.name=="middle" and self.spec["shape"] in SHARED:
                        a[2] -= SHARED[self.spec["shape"]][2]*(ramp(u,-.10,.026)-ramp(u,-.064,.026))
                    if c.name!="thumb":
                        a[FLEX[c.name]] -= line[2]*(ramp(u,.03,.1)-ramp(tail,.035,.080))
                if len(group)==2:
                    if written:
                        u += (.022 if c.name=="index" else (.049 if self.transfer and not self.ease else .041)) if i>=8 else .052
                    else:
                        u += ADVANCE.get(self.spec["shape"],0.)
                    if balance and c.name=="index":
                        a[10] -= .065*(ramp(tail,.045,.075)-ramp(tail,.45,.14))
                    if written:
                        if i<8:
                            a[FLEX[c.name]] += .024*(ramp(u,.003,.042)-ramp(u,.105,.100))
                        if c.name=="ring":
                            a[4] -= .040*(ramp(tail,-.13,.07)-ramp(tail,.045,.085))
                    elif boost_pair:
                        a[FLEX[c.name]] += boost_pair*(ramp(u,-.039,.044)-ramp(u,.08,.085))
                        if c.name=="ring":
                            a[4] -= .018*(ramp(u,-.11,.047)-ramp(u,-.045,.037))
                    extra = max(extra,(elbow-.32)*(ramp(u,-.085,.075)-ramp(tail,.07,.065)))
                    u += index if c.name=="index" else ring
                    a[FLEX[c.name]] -= relief*(ramp(u,.04,.10)-ramp(tail,-.12,.10))
                if c.name=="thumb":
                    stretch = self.slew[0] if self.slew else 0.
                    pulse = ramp(u,-.131-stretch*.60,.09+stretch)-ramp(tail,.06,.075)
                    a[9] += .362*pulse
                    a[10] += (line[1] if line else .785)*pulse-.012*(ramp(tail,.1,.05)-ramp(tail,.19,.10))
                    supports.append(ramp(u,-.083,.067)-ramp(tail,.072,.063))
                else:
                    glide = len(group)==2 and self.spec["shape"] in GLIDE
                    if glide:
                        width,end = GLIDE[self.spec["shape"]]
                        if c.name=="index":
                            end -= .002 if balance else .010
                            tail += .003
                    elif c.name=="index":
                        u += .003
                        tail += .003
                        a[0] -= .024*(ramp(u,-.096,.025)-ramp(u,-.064,.023))
                        a[0] += .526*(ramp(u,-.135,.11)-ramp(u,-.132,.11))
                        a[0] -= .05*(ramp(u,-.079,.022)-ramp(u,-.049,.02))
                        a[0] += .08*(ramp(u,-.040,.019)-ramp(u,-.010,.030))
                    pulse = ramp(u,end-width,width) if glide else ramp(u,-.132,.11)
                    if self.slew and i==10 and c.name=="little":
                        stretch = self.slew[1]
                        pulse = ramp(u,-.132-stretch*.5,.11+stretch)
                    if glide and self.spec["shape"] in STAGE:
                        fraction = STAGE[self.spec["shape"]]
                        start = -.09 if c.name=="index" else -.08
                        pulse = fraction*ramp(u,-.175,.085)+(1-fraction)*ramp(u,start,.075)
                        if self.spec["shape"] in BOOST:
                            boost = BOOST[self.spec["shape"]][int(c.name=="ring")]
                            a[FLEX[c.name]] += boost*(ramp(u,-.054,.046)-ramp(u,.010,.07))
                        if c.name=="ring":
                            a[4] -= (.065 if self.spec["shape"] in SHARED else .04)*(ramp(tail,-.18,.09)-ramp(tail,.05,.08))
                    if glide and balance:
                        force = balance[2] if c.name=="index" else -balance[2]
                        a[FLEX[c.name]] += force*(pulse-ramp(u,.055,.09))
                    release = .05 if c.name=="index" else .054+(self.ring_delay if c.name=="ring" else 0.)
                    a[FLEX[c.name]] += .074*(ramp(u,-.19,.09)-pulse)+.60*(pulse-ramp(tail,release,.08))
                    supports.append(ramp(u,-.057,.055)-ramp(tail,.07,.065))
        a[[12,14,16]] = np.array([-.45,-.32,-.15])*max(supports,default=0.)
        if self.ease and (len(self.task)==20 or self.spec["segment"] in ("bridge","complete")):
            for i in (2,3,6,7,10,12,13,16,17):
                if i>=len(self.task):
                    continue
                u = t-self.task[i].on
                if i in self.ready:
                    gain = .150 if self.slew and i==10 else self.ease[0]
                    a[16] += gain*(ramp(u,-.102,.063)-ramp(u,-.022,.068))
        if self.scale_pair is not None and {0,1}<=self.ready:
            u = t-self.task[0].on
            early,late = self.landing_gain
            adjust = early*(ramp(u,-.123,.032)-ramp(u,-.080,.037))
            adjust -= late*(ramp(u,-.047,.023)-ramp(u,-.012,.038))
            a[[0,4]] += np.array(self.scale_pair)*[1.,self.ring_ratio]*adjust
            if self.recover and 0 in self.reference.estimates:
                trim = self.reference.estimates[0]["trim"]
                weight = float(np.clip(.6+4*trim,0,1))
                a[[0,4]] += np.array(self.recover)*weight*(ramp(u,-.044,.026)-ramp(u,.022,.06))
        if self.loading:
            for group in self.groups:
                i,c = group[0]
                if i not in self.ready:
                    continue
                u = t-c.on
                shape = ramp(u,-.063,.035)-ramp(u,.025,.065)
                if len(self.task)==2:
                    # A smaller isolated chord pickup, after the existing visual gate.
                    a[4] += self.loading*.30*shape
                    a[0] += self.loading*.22*shape
                elif self.advance:
                    amount = self.loading*self.advance*shape
                    if c.name=="thumb":
                        a[9] += .85*amount
                        a[10] += amount
                    elif len(group)==2:
                        a[0] += amount
                        a[4] += .48*amount
        if self.press and self.advance:
            for group in self.groups:
                i,c = group[0]
                if i not in self.ready:
                    continue
                u = t-c.on
                if c.name=="thumb" or len(group)==2:
                    a[16] -= self.press*self.advance*(ramp(u,-.078,.045)-ramp(u,.016,.068))
                if i==10:
                    a[6] += .006*self.advance*(ramp(u,-.114,.034)-ramp(u,-.068,.043))
        a[14] -= extra
        a[0] *= .88
        self.last = a.copy()
        return a


def run(job):
    from .route_screen import fixture
    from .reduced18_margin import trial
    from .reduced18_train import digest
    out,segment,seed,base,shape,pad,*options = job
    delay = 20 if base=="reference" else 40
    spec = dict(policy="duet",start=1,segment=segment,shape=shape,centered=True,setback_mm=7)
    if segment.startswith("lh") or (options and options[0]):
        spec["mirror"] = True
    if len(options)>2 and options[2]:
        spec["pose"] = options[2]
    if len(options)>1 and options[1]:
        if segment!="lhA":
            raise ValueError("resolution probe limited to m1")
        spec["resolution"] = True
    if pad!=100:
        spec["pad_percent"] = pad
    row = trial(seed,"scale",900,42,.675,profile="screen",fixture=fixture("stage2",base),
                delay=str(delay),dual=True,lead=True,spacing=True,semantic="direct",routing=True,
                axis_caps=[.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)],
                inner="ssi",rail=True,piece=spec)
    row["mode"] = "la_candeur_duet"
    tag = "" if pad==100 else f"pad{pad}-"
    if spec.get("mirror"):
        tag = ("left-score-" if segment.startswith("lh") else "left-drill-")+tag
    with (out/f"{tag}{segment}-{shape}-{seed}-{base}.json").open("x") as f:
        json.dump(dict(rows=[row],sources={p.name:digest(p) for p in SCORE.parent.glob("*.py")}),
                  f,allow_nan=False,separators=(",",":"))
    return job[1:],row["sustained"],row["faults"],len(row["events"])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--seed",nargs="+",type=int,required=True)
    parser.add_argument("--segment",nargs="+",choices=["entry13","bar13","index13","hold13",*depth.SEGMENTS,"voices","lhA","lhB","lhAB","lhCC","lh1","lh12","lh17","chord","line","phrase","bridge","complete"],required=True)
    parser.add_argument("--base",nargs="+",choices=["reference","stackHi"],default=["reference"])
    parser.add_argument("--shape",nargs="+",choices=[*voices.VOICES,*SHAPES,*HANDOFF],default=["stock"])
    parser.add_argument("--pad",nargs="+",type=int,choices=[90,100,110],default=[100])
    parser.add_argument("--mirror",action="store_true")
    parser.add_argument("--resolution",action="store_true")
    parser.add_argument("--pose",choices=depth.POSES)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    jobs = [(args.out,g,s,b,w,pad,args.mirror,args.resolution,args.pose) for pad in args.pad for g in args.segment for w in args.shape for s in args.seed for b in args.base]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(run,jobs):
            print(result,flush=True)
