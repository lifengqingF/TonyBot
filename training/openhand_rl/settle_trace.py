"""Evaluator-only G4 relative motion and two-port M1 energy accounting."""
import numpy as np
import mujoco as mj


class ApproachTrace:
    def __init__(self,p,key=67,*,unequal=False):
        self.note = key
        self.start = 3900 if key==67 else 1200
        self.p = p
        m = p.model
        self.ids = [m.tendon(prefix+"index_flex_"+s).id
                    for prefix in ("in_","") for s in ("pull","return")]
        self.pad = m.geom("index_pad").id
        self.key = m.geom(f"piano_key_{key}_surface_0").id
        self.k = m.tendon_stiffness[self.ids]
        self.unequal = unequal
        if not unequal:
            assert np.allclose(self.k[::2],self.k[1::2])
        self.rows = []

    def before(self,i):
        if self.start<=i*.5<=self.start+600:
            p = self.p
            d = p.data
            self.pre = dict(ms=i*.5,depth_mm=p.depth_m(self.note)*1000,
                            key_velocity_mm_s=p.velocity_m_s(self.note)*1000,
                            rotor_mJ=.003*float(d.joint("index_flex").qvel[0])**2,
                            pad_mJ=400*float(d.joint("index_compression").qpos[0])**2)

    def after(self,i):
        if not self.start<=i*.5<=self.start+600:
            return
        p = self.p
        m,d = p.model,p.data
        x = np.maximum(0,d.ten_length[self.ids]-m.tendon_lengthspring[self.ids,1])
        total = 500*float(self.k@(x*x))
        # Ideal relaxation with each pair's sum of extensions fixed. Ignores
        # losses, finite stroke and constraints on achieving the minima.
        differential = 250*float(self.k[::2]@((x[::2]-x[1::2])**2))
        if self.unequal:
            # Exchange length within each pair until both forces match.
            ka,kb = self.k[::2],self.k[1::2]
            differential = 500*float(np.sum((ka*x[::2]-kb*x[1::2])**2/(ka+kb)))
        dist = 1000*mj.mj_geomDistance(m,d,self.pad,self.key,.1,None)
        prev = self.rows[-1]["gap_mm"] if self.rows else None
        self.rows.append(dict(**self.pre,gap_mm=dist,
                              closing_mm_s=None if prev is None else (prev-dist)*2000,
                              line_mJ=total,differential_mJ=differential,
                              force_N=p._contact[self.note],amps=float(d.ctrl[0])))
