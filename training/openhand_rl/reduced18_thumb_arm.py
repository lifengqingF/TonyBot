"""H: hierarchical arm reposition, thumb alignment and strike."""
import math
import numpy as np

from .reduced18_reach import template
from .reduced18_drive import DT
from .reduced18_thumb_bench import main
from .reduced18_thumb_policy import Thumb,ramp


class Recovery(Thumb):
    """Slew from previous current to lift over 45 ms and latch opposition."""
    def __init__(self,policy):
        super().__init__(policy)
        self.prev = np.array([0.,-.012,-.145])
        self.abort_time = None

    def command(self,t):
        request = super().command(t)
        if not self.abort:
            self.prev = request.copy()
            return request
        if self.abort_time is None:
            self.abort_time = t
        return self.prev+(request-self.prev)*ramp(t,self.abort_time,.045)


class Fixed:
    mount = None
    onset = .38
    controller = Recovery

    def evaluate(self,p,i):
        pass

    def result(self,bad):
        return {}


def attach(root,thumb,pos):
    arm,specs,_ = template("arm",.95,True)
    upper = arm.find("worldbody/body")
    hand = upper.find("body/body")
    # Rotate the planar benchmark by 90 degrees about vertical.
    upper.attrib.pop("euler")
    c,s = math.cos(.45)/math.sqrt(2),math.sin(.45)/math.sqrt(2)
    upper.set("quat",f"{c} {-s} {s} {c}")
    y = .32*(math.cos(-.9)+math.cos(.6))
    z = .32*(math.sin(-.9)+math.sin(.6))
    upper.set("pos",f"{pos[0]-.0235} {pos[1]-.08-y} {pos[2]-z}")
    # Horizontal adapter in neutral wrist frame, local X points towards keys.
    x0,z0 = .08*math.cos(.6),-.08*math.sin(.6)
    hand.find("geom").set("fromto",f"0 0 0 {x0} 0 {z0}")
    thumb.set("pos",f"{x0} 0 {z0}")
    c,s = math.cos(.3)/math.sqrt(2),math.sin(.3)/math.sqrt(2)
    thumb.attrib.pop("euler")
    thumb.set("quat",f"{c} {-s} {s} {-c}")
    hand.find("site").set("name","wrist_B")
    # Bench return springs. Fixed preloads include nominal static gravity.
    for joint,k,b,load in zip(upper.iter("joint"),
            [2.,65.,8.,42.,3.,7.,.55],[.85,2.,.4,1.,.08,.1,.04],
            [0.,.25,0.,.141,0.,.035,0.]):
        joint.set("stiffness",str(k))
        joint.set("damping",str(b))
        joint.set("springref",str(load/k))
    for geom in upper.iter("geom"):
        geom.set("contype","2")
        geom.set("conaffinity","1")
    hand.append(thumb)
    root.find("worldbody").append(upper)
    return specs


class Coordinator:
    def __init__(self,policy):
        self.local = Recovery(policy)
        self.last_arm = np.zeros(7)
        self.aligned = False

    @property
    def error(self):
        return self.local.error

    @property
    def abort(self):
        return self.local.abort

    @property
    def ready(self):
        return self.local.ready

    def observe(self,t,rgb):
        self.local.observe(t,rgb)
        if not self.aligned and t>=1.36 and not self.abort:
            self.local.origin = self.error
            self.local.began = t
            self.aligned = True

    def command(self,t):
        currents = self.local.command(t)
        if not self.aligned:
            currents[0] = self.local.op = 0.
        if self.local.last is not None and not self.abort:
            move = ramp(t,.09,.85)
            # Shoulder yaw and counter-rotation of wrist deviation.
            arm = np.array([-.339,0.,0.,0.,0.,0.,.191])*move
            if self.ready:
                support = ramp(t,self.local.start+.048,.067)-ramp(t,self.local.release+.012,.063)
                arm += np.array([0.,-.45,0.,-.32,0.,-.15,0.])*support
            self.last_arm = arm
        held = self.last_arm.copy()
        if self.abort:
            held[[1,3,5]] *= 1-ramp(t,self.local.abort_time,.045)
        return np.concatenate((currents,held))


class Arm:
    mount = staticmethod(attach)
    controller = Coordinator
    onset = 1.78

    def __init__(self):
        self.reach = {}
        self.limit = 0.
        self.drift = 0.
        self.yaw_error = 0.
        self.pad_error = 0.

    def evaluate(self,p,i):
        site = p.data.site("wrist_B")
        if i==0:
            self.initial = site.xpos.copy()
            self.axis = site.xmat.reshape(3,3)[:,0].copy()
        # Twelve passive hinges immediately precede the ten independent rotors.
        q = p.data.qpos[-22:-10]
        low,high = p.model.jnt_range[-22:-10].T
        self.limit = max(self.limit,float(np.max(np.maximum(low-q,q-high))))
        if i>=3000:
            err = site.xpos-self.initial-[.0235,0,0]
            self.drift = max(self.drift,float(np.linalg.norm(err)*1000))
            self.yaw_error = max(self.yaw_error,float(np.degrees(np.arccos(np.clip(
                site.xmat.reshape(3,3)[:,0]@self.axis,-1.,1.)))))
        if p.data.ncon:
            self.pad_error = max(self.pad_error,float(abs(p.data.geom("pad").xpos[0])*1000))
        if i in (3000,3560,4200):
            shift = (site.xpos-self.initial)*1000
            direction = site.xmat.reshape(3,3)[:,0]
            angle = np.degrees(np.arccos(np.clip(direction@self.axis,-1.,1.)))
            self.reach[str(i)] = [round(float(v),3) for v in (*shift,angle)]

    def result(self,bad):
        x,y,z,a = self.reach["3000"]
        if np.linalg.norm([x-23.5,y,z])>5:
            bad.add("wrist_position")
        if a>5:
            bad.add("wrist_direction")
        if self.limit>.005:
            bad.add("joint_limit")
        if self.drift>5 or self.yaw_error>5:
            bad.add("wrist_drift")
        return dict(reach=self.reach,limit=self.limit,drift_mm=self.drift,
                    direction_deg=self.yaw_error,pad_error_mm=self.pad_error)


if __name__=="__main__":
    import sys
    fixed = "--fixed" in sys.argv
    if fixed:
        sys.argv.remove("--fixed")
    main(Fixed if fixed else Arm)
