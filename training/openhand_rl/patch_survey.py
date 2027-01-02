"""Offline optical mounting study. No extra views ever enter control."""
import json
from pathlib import Path
import sys
import numpy as np
import mujoco as mj
from .key_patch import PaintedFront
from .descent_screen import run
from .semantic_provider import calibration,cameras


def survey(out):
    out.mkdir(parents=True)
    original = PaintedFront.capture
    rows = []

    def capture(self,d,ms):
        frame = original(self,d,ms)
        if ms!=6300:
            return frame
        cams = cameras(self.m)
        fixed = self.cals
        rng = self.rng
        self.rng = np.random.default_rng(0)
        for az in range(180,361,10):
            for el in (-45,-55,-65,-75,-85):
                cam = cams[0]
                cam.azimuth,cam.elevation = az,el
                cam.lookat[0] = 0.
                self.cals = calibration(self.m,d,[cam],mj.MjvOption())
                # The extra rail draws use an independent generator.
                cal = self.cals[0]
                rot = d.geom_xmat[self.key].reshape(3,3)
                centers = d.geom_xpos[self.key]+self.local@rot.T
                blockers = []
                for center in centers:
                    v = center-np.array(cal.origin_m)
                    hit = np.zeros(1,np.int32)
                    mj.mj_ray(self.m,d,np.array(cal.origin_m),v/np.linalg.norm(v),self.groups,True,-1,hit)
                    blockers.append(self.m.geom(hit[0]).name if hit[0]>=0 else None)
                saved = self.rail.rng
                self.rail.rng = np.random.default_rng(0)
                marks = original(self,d,ms)[1]
                self.rail.rng = saved
                rows.append([az,el,marks,blockers])
        self.cals,self.rng = fixed,rng
        return frame

    PaintedFront.capture = capture
    try:
        run((out,"rearA",20315300,"reference","20",0,None,"index13"))
    finally:
        PaintedFront.capture = original
    with (out/"mount.audit").open("x") as stream:
        json.dump(rows,stream)


if __name__=="__main__":
    survey(Path(sys.argv[1]))
