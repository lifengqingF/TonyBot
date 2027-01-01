"""Independent driver status interlock and offline physical audit."""
import numpy as np
from .reduced18_drive import P,KT


# status delay, group delivery delay in us, missing recipient group
LINKS = {"single":(None,None,None),"group":(500,500,None),
         "relief":(500,500,None),"lag":(8000,4000,None),"split":(500,500,"arm"),
         "raise":(500,500,None),"lift":(500,500,None),"slow":(8000,4000,None),"partial":(500,500,"arm"),
         "lost":(None,None,"all")}


# M9, M10, M12, M14, M16, M18 targets in A. None preserves relief.
UNLOAD = {
    "relief":None,
    "pivot":(-.335,.108,-.065,None,None,.224),
    "curl":(-.335,.145,-.065,None,None,.224),
    "glide":(-.335,.075,-.065,None,None,.224),
    "guide":(-.335,.035,-.078,None,None,.224),
    "tuck":(-.335,.068,-.078,None,None,.224),
    "slowarc":(-.335,.035,-.078,None,None,.224),
    "early":(-.335,.035,-.078,None,None,.224),
    "arc":(-.335,-.012,None,None,None,None),
    "sweep":(-.335,-.012,-.092,None,None,.04),
    "tilt":(-.334,-.012,-.093,.21,.21,.04),
    "fold":(-.337,.028,-.090,None,None,.025),
}


def unload(link,elapsed,origin,standard):
    spec = UNLOAD[link]
    if spec is None:
        return standard
    for j,goal in zip((8,9,11,13,15,17),spec):
        if goal is None:
            continue
        start,width = (45000,250000) if j!=9 else (0,60000)
        if link in ("pivot","curl","glide"):
            start,width = (0,90000)
            if j==8:
                # Let the yaw move begin before swinging across the front edge.
                mid = origin[j]+.055
                if elapsed<=45000:
                    u = elapsed/45000
                    standard[j] = origin[j]+(mid-origin[j])*u*u*(3-2*u)
                else:
                    u = min(1.,(elapsed-45000)/165000)
                    standard[j] = mid+(goal-mid)*u*u*(3-2*u)
                continue
            if j==9:
                width = 65000
        if link in ("guide","tuck","slowarc","early"):
            start,width = {8:(55000,220000),9:(0,60000),11:(0,190000),
                           17:(0,190000)}[j]
            if link=="slowarc" and j==8:
                start,width = 80000,400000
            if link=="early" and j==8:
                start,width = 0,120000
            if j==9 and elapsed>60000:
                start,width = 60000,120000
                u = min(1.,(elapsed-start)/width)
                standard[j] = -.012+(goal+.012)*u*u*(3-2*u)
                continue
            if j==9:
                goal = -.012
        u = max(0.,min(1.,(elapsed-start)/width))
        standard[j] = origin[j]+(goal-origin[j])*u*u*(3-2*u)
    return standard


class Interlock:
    """Only the trip timestamp, failed channel and command history are visible."""
    def __init__(self,link,posture=None):
        self.posture = posture
        self.link = link
        self.notify = self.apply = self.origin = self.target = None

    def command(self,us,trip,motor,request,previous):
        latency,delivery,missing = LINKS[self.link]
        if trip is None or latency is None:
            return request
        if self.notify is None:
            self.notify = trip+latency
            self.apply = 1000*np.ceil((self.notify+delivery)/1000)
        if us<self.apply:
            return request
        if self.origin is None:
            self.origin = previous.copy()
            self.target = a = self.origin.copy()
            a[:8:2] = np.minimum(a[:8:2],-.05)
            a[9] = -.060 if motor==11 else -.012
            a[10] = min(a[10],-.180)
            a[[12,14,16]] = 0.
            if motor==11 and self.link=="lift":
                a[9] = -.012
                a[[12,14,16]] = [.14,.10,.047]
            if self.link=="raise":
                a[[12,14,16]] = [.42,.32,.38]
            if self.link in ("relief","lag","split"):
                a[[12,14,16]] = [.28,.20,.12]
                if motor==11:
                    a[9] = -.012
            # Frozen spread, opposition, yaw and deviation. No opposing
            # torque request to a latched-off rotor.
            self.origin[motor-1] = a[motor-1] = 0.
        u = min(1.,(us-self.apply)/60000.)
        out = self.origin+(self.target-self.origin)*(u*u*(3-2*u))
        if self.posture and motor==11:
            out = unload(self.posture,us-self.apply,self.origin,out)
        if missing=="arm":
            out[11:] = request[11:]
        return out

    def report(self):
        return dict(link=self.link,notify_us=self.notify,apply_us=self.apply,
                    origin_A=None if self.origin is None else self.origin.tolist(),
                    target_A=None if self.target is None else self.target.tolist())


class Audit:
    """Evaluator only. Never supplied to Interlock or policy."""
    def __init__(self):
        self.heat = self.work = self.peak = self.failed_heat = 0.
        self.snapshots = []

    def sample(self,us,drive,loop):
        if loop.trip_us is None:
            return
        j = loop.spec.motor-1
        keep = us+loop.tick[:,0]>=loop.trip_us
        current = loop.tracked[keep]
        heat = (current**2).sum(axis=0)*P["phase_resistance_ohm"]*loop.h*1e-6
        self.heat += float(heat.sum())
        self.failed_heat += float(heat[j])
        self.peak = max(self.peak,float(abs(current).max()))
        self.work += float((loop.torque_current[keep]*drive.d.qvel[drive.v]).sum()*KT*loop.h*1e-6)
        if us%10000==0 or not self.snapshots:
            k = drive.m.tendon_stiffness
            tension = drive.tensions()
            elastic = 500*float(np.sum(tension[k>0]**2/k[k>0]))
            self.snapshots.append([us,elastic,float(tension.min()),float(tension.max()),
                                   current[-1,j].item(),float(abs(current[-1]).max())])

    def report(self):
        return dict(copper_J=self.heat,failed_copper_J=self.failed_heat,shaft_J=self.work,
                    peak_A=self.peak,snapshots=self.snapshots)


def score(row):
    g = row["config"]["inner"]
    link = row["config"]["interlock"]
    trip = g["trip_us"]
    if trip is None:
        return dict(strict=int(row["sustained"]))
    def later(us):
        if us is None:
            return None
        return [e["midi"] for e in row["events"]
                if e["type"]=="key_on" and e["time_s"]*1e6>us+1e-5]
    contacts = row["contacts"]
    prior = {tuple(c[2:]) for c in contacts if c[0]*500<=trip}
    new = [c for c in contacts if c[0]*500>trip]
    repeat = sum(tuple(c[2:]) in prior for c in new)
    physical = sorted(set(row["faults"])-{"encoder_trip","sequence","unready","no_under","timing","hold"})
    on = later(trip)
    off = [e["midi"] for e in row["events"] if e["type"]=="key_off" and e["time_s"]*1e6>trip]
    clean = (not on and not new and not physical and not row["late_contacts"]
             and not row["passed"] and not row["sustained"] and "encoder_trip" in row["faults"])
    return dict(strict=int(row["sustained"]),contained=int(clean),after_trip=on,
                after_notify=later(link["notify_us"]),after_apply=later(link["apply_us"]),
                offs=off,new_spans=len(new),repeat_prior=repeat,physical=physical)
