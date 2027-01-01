"""Opening repeat into m9, one plant, one optical tracker and absolute clock."""
from dataclasses import replace
from .semantic_candeur import Opening,plan as opening_plan,ramp
from .candeur_duet import Attack,Duet,SURVEY,plan as duet_plan

OPEN = dict(start=1,policy="lead",touch="paired",count=122,repeat=True,
            adaptive=True,centered=True,setback_mm=7)
SWITCH_MS = 114400


def plan(spec):
    if spec["shape"]!="handoff" and spec["shape"] not in SURVEY:
        raise ValueError("bridge requires frozen handoff")
    first = opening_plan(OPEN)
    bars = [1+i//8 for i in range(61)]*2
    pulses = tuple(Attack(c.midi,c.name,c.on,c.column,.16,bar) for bar,c in zip(bars,first,strict=True))
    ninth = duet_plan(dict(segment="phrase" if spec.get("segment")=="complete" else "line"))
    following = tuple(replace(c,on=c.on+SWITCH_MS*.001) for c in ninth)
    assert abs(following[0].on-pulses[-1].on-3.6)<1e-8
    return pulses+following


class Bridge:
    def __init__(self,task,cal,spec):
        self.task = task
        self.left = Opening(task[:122],cal,OPEN)
        self.right = Duet(task[122:],cal,spec)
        self.visual = self.right.visual = self.left.visual
        self.approach,self.second = self.left.approach,self.left.second
        self.feedback = self.left.feedback
        self.samples,self.motion = {},None

    @property
    def abort(self):
        return self.left.abort if self.left.abort is not None else self.right.abort

    @property
    def ready(self):
        return self.left.ready | {122+i for i in self.right.ready}

    @property
    def permissions(self):
        return self.left.permissions+[[122+i,*tail] for i,*tail in self.right.permissions]

    def observe_packet(self,p):
        active = self.left if p.receipt_ms<SWITCH_MS else self.right
        return active.observe_packet(p)

    def command(self,ms):
        if ms<SWITCH_MS or self.left.abort is not None:
            a = self.left.command(ms)
            if self.left.abort is None and ms>=112650:
                # Same motor return as after the first m8. Complete by 114.17 s.
                home = ramp(ms*.001,112.65,1.52)
                a[11] -= (.44-self.left.trim)*home
                a[17] += .43*home
                a[10] += .045*home
                self.left.last = a.copy()
            return a
        if ms==SWITCH_MS:
            self.right.last = self.left.last.copy()
        return self.right.command(ms)
