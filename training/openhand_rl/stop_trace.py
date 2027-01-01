"""Read-only evaluator for C4, F4 and G4 loss. Never passed to the controller."""
import numpy as np
from .settle_trace import ApproachTrace
from .semantic_rollback import Energy


class Window:
    def __init__(self,p,stamp):
        self.p = p
        self.stamp = stamp
        self.key = min((60,65,67),key=lambda n:abs(stamp-{60:550,65:3250,67:4150}[n]))
        self.thumb = self.key!=67
        self.sensor = Energy(p) if self.thumb else ApproachTrace(p)
        self.rows = []

    def before(self,i):
        if not -100<=i*.5-self.stamp<=380:
            return
        p = self.p
        m,d = p.model,p.data
        if self.thumb:
            trace = self.sensor
            x = np.maximum(0.,trace.mat@d.qpos-m.tendon_lengthspring[trace.lines,1])
            k = m.tendon_stiffness[trace.lines]
            assert np.allclose(k[::2],k[1::2])
            v = d.qvel[m.jnt_dofadr[m.actuator_trnid[8:11,0]]]
            self.pre = dict(ms=i*.5,depth_mm=p.depth_m(self.key)*1000,
                            key_velocity_mm_s=p.velocity_m_s(self.key)*1000,
                            line_mJ=500*float(k@(x*x)),
                            differential_mJ=250*float(k[::2]@((x[::2]-x[1::2])**2)),
                            pad_mJ=400*float(d.joint("thumb_compression").qpos[0])**2,
                            rotor_mJ=.003*float(v@v))
        else:
            self.sensor.start = self.stamp-100
            self.sensor.before(i)

    def after(self,i):
        if not -100<=i*.5-self.stamp<=380:
            return
        if self.thumb:
            row = dict(**self.pre,force_N=self.p._contact[self.key])
        else:
            self.sensor.after(i)
            row = self.sensor.rows[-1]
        row["currents_A"] = self.p.data.ctrl[[0,1,2,3,8,9,10,12,14,16]].tolist()
        self.rows.append(row)
