"""E3 centred left triads, using anatomically ordered shared channels."""
from .semantic_candeur import FLEX,ramp,midi
from .candeur_reference import plane
import numpy as np

SEGMENTS = {"lhA":(1,), "lhB":(2,), "lhAB":(1,2), "lhCC":(1,2)}
FINGERS = {1:("little","ring","index"),2:("little","middle","thumb")}
PROFILES = {"fan1":(.11,.0),"fan2":(.14,.0),"fan3":(.08,.0)}


SPREAD = {"arc1":(.10,.0),"arc2":(.10,.015),"arc3":(.10,.035)}
BRACE = {"brace1":(.043,.04),"brace2":(.085,.08),"brace3":(.12,.105)}
CHARGE = {"fillA":.06,"fillB":.096,"fillC":.134}
PAUSES = {"gap0":0.,"gap30":.030,"gap60":.060,"gap90":.090}
REARM = {"reset5":.005,"reset12":.012,"reset19":.019,"reset26":.026}
RESTRIKE = {"rise1":.033,"rise2":.038,"rise3":.043,"rise4":.048}
RETURN = {"line1":(.028,.050,.040),"line2":(.030,.050,.040),
          "line3":(.032,.046,.055),"line4":(.034,.046,.055)}
# First value is the nominal articulation in seconds, second the symmetric
# mechanical M7 branch preload in newtons. No feedback from the key evaluator.
WATCH = {"watch":(0.,4.8),"short":(.100,4.8),"loose":(.100,4.4),"taut":(.100,5.2)}
WATCH.update({"slow":(0.,4.8),"gapSlow":(.1,4.8),"gapHigh":(.1,5.2)})
RETURN.update(dict.fromkeys(WATCH,(.032,.059,.042)))
RETURN.update(dict.fromkeys(("slow","gapSlow","gapHigh"),(.032,.095,.012)))
RESTRIKE.update({k:v[0] for k,v in RETURN.items()})
REARM.update(RESTRIKE)
PAUSES.update(REARM)
BRACE.update(dict.fromkeys((*CHARGE,*PAUSES),BRACE["brace2"]))
SPREAD.update(dict.fromkeys(BRACE,(.10,.015)))
TOUCH = {"bed1":(.16,.105),"bed2":(.21,.090),"bed3":(.26,.075)}
FLOAT = {"low1":(.10,.140),"low2":(.13,.130),"low3":(.16,.12)}
# Index pickup, thumb lead (s), other digit pickup, second ramp width (s)
PHASE = {"padA":(.600,.020,.638,.148),"padB":(.615,.032,.620,.155),
         "padC":(.628,.042,.605,.162)}
CENTER = {"trim8":.012,"trim16":.024}
PHASE.update(dict.fromkeys(CENTER,PHASE["padA"]))
FLOAT.update({k:(.10,v[3]) for k,v in PHASE.items()})
TOUCH.update(FLOAT)
SPREAD.update(dict.fromkeys(TOUCH,(.10,.0)))
PROFILES.update(SPREAD)


def plan(segment):
    from .piano import piano_geometry
    from .candeur_duet import Attack
    from .candeur_clock import shared
    keys = {k.midi:k.x_m*1000 for k in piano_geometry(36,67)}
    rows = shared()["hands"]["LH"]
    task = []
    for slot,bar in enumerate(SEGMENTS[segment]):
        notes = [n for n in rows if n["slot"]==bar]
        for n,finger in zip(notes,FINGERS[bar],strict=True):
            key = midi(n["pitch"])
            if segment=="lhCC" and key!=48:
                continue
            x = keys[key]
            task.append(Attack(key,finger,1.35+7.2*slot,-83+26.95*((25-x)/23.5+2),
                               .9*(n["end8"]-n["start8"]),bar))
    return tuple(task)


def observed_return(samples,off_ms):
    """Optical proxy for a cleared pad. Key-off is checked independently."""
    if len(samples)<3:
        return False
    t,receipt,h = samples[-1]
    prev,_,old = samples[-2]
    return (t>=off_ms and t-prev==20 and 0<=receipt-t<=45 and h>=10
            and h-old>=1.0 and any(x[2]<0 for x in samples[:-2]))


class Fan:
    def __init__(self,driver,shape):
        self.center = CENTER.get(shape)
        self.trim = 0.
        self.lateral = []
        self.phase = PHASE.get(shape)
        self.soft = shape in FLOAT
        self.touch = TOUCH.get(shape)
        self.yaw,offset = PROFILES[shape]
        self.watch = WATCH.get(shape)
        if self.watch and driver.spec["segment"]!="lhCC":
            raise ValueError("optical release is an isolated C3 experiment")
        self.retry_ms = None
        self.lift_samples = []
        self.width,self.boost = RETURN.get(shape,(0.,.032,.119))[1:]
        self.restrike = shape in RESTRIKE
        self.rearm = shape in REARM
        self.pause = PAUSES.get(shape,0.)
        self.load = CHARGE.get(shape,.096 if shape in PAUSES else 0.)
        self.brace = BRACE.get(shape)
        self.arc = shape in SPREAD
        self.offset = offset
        self.bias = dict.fromkeys(("index","middle","ring","little","thumb"),0.)
        if self.arc:
            self.bias.update(index=-.040,middle=-.034,ring=-.037,little=.061,thumb=.055)

        if self.watch:
            for stamp in range(8240,8761,20):
                driver.reference.goals[stamp] = (8550,stamp-8550)
        self.windows = {}
        self.estimates = {}
        # Collect both free and active pads using the surveyed reference.
        for c in driver.task:
            goal = round(c.on*1000)
            for rel in (-290,-270,-250):
                driver.reference.goals[goal+rel] = (goal,rel)

    def observe(self,ctrl,p,points):
        ms = p.receipt_ms
        stamp = p.views[0].capture_ms
        for name in self.bias:
            cues = [c for c in ctrl.task if c.name==name]
            if not cues or name not in points:
                continue
            # Pre-position free digits, including the second triad, throughout m1.
            if (960 if self.arc else 600)<=ms<=cues[0].on*1000-140:
                err = ctrl.visual.points[name][0]-cues[0].column
                gain = .00032 if name=="thumb" else -.00036
                if self.arc:
                    gain *= .38
                self.bias[name] = float(np.clip(self.bias[name]+gain*err,-.065,.065))
        if self.center and 1020<=stamp<=1460:
            # Canonical C3 is two white-key pitches right of surveyed E3.
            if "little" not in points:
                ctrl.visual.fault = "missing_lateral"
                return
            error = 47.-1000*float(points["little"][0])
            speed = 0.
            if self.lateral and stamp-self.lateral[-1][0]==20:
                speed = (self.lateral[-1][1]-error)/20
            predicted = error-np.clip(speed,-.12,.12)*(ms-stamp+20)
            target = float(np.clip(predicted*.004,-self.center,self.center))
            self.trim += float(np.clip(target-self.trim,-.004,.004))
            self.lateral.append([stamp,error,speed,self.trim])
        if stamp not in ctrl.reference.goals:
            return
        goal,rel = ctrl.reference.goals[stamp]
        datum = plane(ctrl.cal,ctrl.sidecar[1],True) if ctrl.sidecar and ctrl.sidecar[0]==stamp else None
        if not datum:
            ctrl.visual.fault = "survey"
            return
        ctrl.reference.frames[stamp] = ctrl.sidecar[1]
        if self.watch and goal==8550 and self.retry_ms is None:
            if "little" not in points or sum(any(f.label=="little" and f.status=="visible" and f.confidence>=.5
                  for f in v.features) for v in p.views)<2:
                ctrl.visual.fault = "missing_lift"
                return
            self.lift_samples.append([stamp,ms,float(1000*points["little"][2]-datum[0])])
            if observed_return(self.lift_samples,8550-1000*self.watch[0]):
                self.retry_ms = ms
        if rel not in (-290,-270,-250):
            return
        for name in ("thumb","ring","middle","index","little"):
            if name not in points or sum(any(f.label==name and f.status=="visible" and f.confidence>=.5
                for f in v.features) for v in p.views)<2:
                ctrl.visual.fault = "missing_pad"
                return
            series = self.windows.setdefault(str(goal)+name,[])
            series.append([rel,ms-stamp,1000*points[name][2]-datum[0]])
            if rel==-250 and len(series)==3:
                self.estimates[str(goal)+name] = [float(np.mean([s[2] for s in series])),
                                                  (series[2][2]-series[0][2])/40]

    def command(self,ctrl,ms):
        a = np.zeros(18)
        a[:8:2] = -.05
        a[9:11] = [-.012,-.145]
        t = ms*.001
        shift = ramp(t,.09,.62)
        a[11],a[17] = self.yaw*shift,-.143*shift
        for name,bias in self.bias.items():
            a[8 if name=="thumb" else FLEX[name]+1] = bias*ramp(t,.12,.56)
        if self.center:
            a[7] += self.trim*(1-ramp(t,1.48,.18))
        support = 0.
        pinky = 0.
        for i,c in enumerate(ctrl.task):
            if i not in ctrl.ready:
                continue
            u = t-c.on
            end = u-c.hold
            estimate = self.estimates.get(str(round(c.on*1000))+c.name)
            if estimate is None:
                continue
            if self.watch:
                if i==0:
                    end += self.watch[0]
                elif self.retry_ms is None:
                    continue
            h,v = estimate
            ref = 12 if c.name=="thumb" else 24
            correction = float(np.clip(.002*(h-ref)+.03*v,-.009,.009))
            x = u+correction
            if self.touch:
                # Smooth preload from readiness, then load through a second ramp.
                rise,width = self.touch
                x += {"index":.005,"ring":.003,"middle":.002,"thumb":-.008,"little":0.}[c.name]
                rise1 = ramp(x,-.202,.091)
                rise2 = ramp(x,-.138,width)
                if self.soft:
                    x += {"index":-.016,"ring":.018,"middle":.013,"thumb":.017,"little":.022}[c.name]
                    if self.phase:
                        x += {"index":.012,"ring":.009,"middle":.016,
                              "thumb":self.phase[1],"little":.009}[c.name]
                        if c.name in ("index","thumb"):
                            width = .14
                    rise1 = ramp(x,-.178,.089)
                    rise2 = ramp(x,-.136,width)
                if c.name=="little":
                    a[7] += .035*(ramp(u,-.147,.087)-ramp(end,.01,.15))
                if c.name=="thumb":
                    a[8] -= .024*(ramp(u,-.12,.18)-ramp(end,.01,.1))
                    pulse = .23*rise1+.77*rise2-ramp(end,-.125,.084)
                    if self.soft:
                        a[9] += .066*(ramp(u,-.108,.092)-ramp(u,.03,.1))
                        a[10] += .068*(ramp(u,-.108,.092)-ramp(u,.03,.1))
                    if self.phase:
                        boost = ramp(x,-.124,.100)-ramp(u,.030,.115)
                        a[9] += .023*boost
                        a[10] += .029*boost
                    if self.center:
                        a[10] -= .039*(ramp(u,-.052,.066)-ramp(u,.06,.12))
                    a[9] += .395*pulse
                    a[10] += .707*pulse-.060*(ramp(end,-.096,.08)-ramp(end,.12,.24))
                else:
                    j = FLEX[c.name]
                    lift = ramp(end,-.156 if c.name=="index" else -.138,.146)
                    if self.center and c.name in ("little","middle"):
                        lift = ramp(end,-.153,.178)
                    full = .57 if self.soft and c.name=="index" else .658
                    if self.phase:
                        full = self.phase[0 if c.name=="index" else 2]
                    a[j] += rise*rise1+(full-rise)*rise2-full*lift
                    a[j] -= (full-.508)*(ramp(u,.03,.13)-ramp(end,-.155,.115))
                support = max(support,ramp(u,-.15,.12)-ramp(end,-.096,.085))
                continue
            if self.rearm and c.name=="little":
                if i:
                    u = (ms-self.retry_ms)*.001-.088 if self.watch else u+.034
                elif len(ctrl.task)>1 and ctrl.task[-1].bar==2:
                    end += .028 if self.restrike else .034
            if self.brace and c.name=="little":
                pinky = max(pinky,ramp(u,-.137,.084)-ramp(end,.02,.15))
            if c.name=="thumb":
                pulse = ramp(x,-.178,.105)-ramp(end,-.105,.085)
                if self.load:
                    pulse = ramp(x,-.178,.105)-ramp(end,-.127,.080)
                    a[8] -= .014*ramp(end,-.146,.090)
                    a[9] += self.load*.66*(ramp(u,-.085,.065)-ramp(u,.040,.12))
                    a[10] += self.load*.68*(ramp(u,-.085,.065)-ramp(u,.040,.12))
                a[9] += .385*pulse
                a[10] += .705*pulse
            elif self.arc:
                j = FLEX[c.name]
                lead = {"index":.030,"middle":.036,"little":.014,"ring":.006}[c.name]
                if i and c.name=="little":
                    rise = ramp(u,-.052+self.pause,.060)
                else:
                    rise = ramp(x+lead,-.164,.168)
                lift = ramp(end,-.128,.134)
                if self.brace:
                    lift = ramp(end,-.156 if c.name=="index" else -.138,.146)
                    if c.name=="index":
                        rise = ramp(x+.014,-.164,.168)
                if self.load:
                    if c.name=="index":
                        rise = ramp(x+.024,-.191,.209)
                    elif c.name=="middle":
                        rise = ramp(x,-.180,.165)
                    if i and c.name=="little":
                        rise = ramp(u,-.052+self.pause,.060)
                        if self.restrike:
                            rise = (ramp(ms*.001,self.retry_ms*.001,self.width) if self.watch
                                    else ramp(u,-.052+self.pause,self.width))
                            a[j] += self.boost*(rise-ramp(ms*.001-self.retry_ms*.001 if self.watch else u,.070,.090))
                    else:
                        boost = .038 if c.name=="index" else self.load
                        a[j] += boost*(ramp(u,-.096,.063)-ramp(u,.036,.089))
                a[j] += .56*(rise-lift)
                if not (self.watch and i):
                    a[j] += self.offset*(ramp(u,-.087,.043)-ramp(u,.028,.059))
                a[j] -= .052*(ramp(u,.060,.125)-ramp(end,-.155,.090))
            else:
                j = FLEX[c.name]
                rising = ramp(x,-.155,.125)
                if i and c.name=="little":
                    rising = ramp(u,-.055+self.pause,.066)
                a[j] += (.53 if c.name=="index" else .55)*(rising-ramp(end,-.115,.105))
            support = max(support,ramp(u,-.088,.065)-ramp(end,-.09,.08))
        a[7] += (.033 if self.load else .016)*pinky
        a[[12,14,16]] = np.array([-.45,-.38,-.15])*support
        if self.touch:
            load = max((ramp(t-c.on,-.14,.112)-ramp(t-c.on,.02,.13)
                        for i,c in enumerate(ctrl.task) if i in ctrl.ready),default=0.)
            a[14] -= .09*load
            a[16] -= .105*load
            if self.soft:
                a[10] -= .066*max(ramp(t-c.on-c.hold,-.096,.08)-ramp(t-c.on-c.hold,.12,.24) for c in ctrl.task)
        if self.brace:
            extra = max((ramp(t-c.on,-.127,.087)-ramp(t-c.on,.024,.12)
                         for i,c in enumerate(ctrl.task) if i in ctrl.ready),default=0.)
            a[16] -= extra*self.brace[0]
            a[14] -= extra*self.brace[1]*(1-ramp(t,7.,.30) if self.rearm else 1)
            a[10] -= .060*max(ramp(t-c.on-c.hold,-.096,.08)-ramp(t-c.on-c.hold,.12,.24) for c in ctrl.task)
        ctrl.last = a.copy()
        return a
