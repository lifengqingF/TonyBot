"""Clocked F4 rollback on a latched semantic fault only."""
from .semantic_reel import ReelGuard
from .reduced18_visual_policy import ramp


class Rollback(ReelGuard):
    def __init__(self,mode,radius,calibrations,mm):
        super().__init__(mode,radius,calibrations,mm,"lateral")
        self.variant_name = "rollbackbase"
        self.rollback = (.032,-.03,-.06,-.04,.24,.135,.025)

    def command(self,ms):
        fixed = self.variant_name in ("rollback","rollback2")
        if fixed and not getattr(self,"screen",False):
            stamp = self.abort if self.abort is not None else ms*.001
            width = .027 if self.variant_name=="rollback2" and stamp-self.e-self.beat<-.060 else .050
            self.rollback = (width,-.031,-.069,-.017,-.18,-.024,.015)
        if self.visual.fault:
            self.unload = self.rollback if not fixed else (
                *self.rollback[:4],0.,0.,self.rollback[-1])
        a = super().command(ms)
        if (fixed and self.abort is not None
                and -.095<=self.abort-self.e-self.beat<0):
            elapsed = ms*.001-self.abort
            a[9] = self.last[9]+(self.rollback[5]-self.last[9])*ramp(elapsed,0.,self.rollback[0])
            a[10] = self.last[10]+(self.rollback[4]-self.last[10])*ramp(elapsed,0.,self.rollback[0])
            # Eliminate transient support terms trapped in the frozen prepare().
            for j in (12,14,16):
                a[j] = self.last[j]*(1-ramp(elapsed,0.,self.rollback[0]))
        if (self.variant_name=="neutral" and self.abort is not None
                and -.095<=self.abort-self.e-self.beat<0):
            for j in (12,14,16):
                a[j] = self.last[j]*(1-ramp(ms*.001-self.abort,0.,self.rollback[0]))
        return a


class Energy:
    """Evaluator only. Rebuild fixed line lengths at pre-step q, not cached prior lengths."""
    def __init__(self,p):
        import numpy as np
        self.p = p
        m = p.model
        self.lines = [j for j in range(m.ntendon) if m.tendon(j).name.startswith("thumb_")]
        assert len(self.lines)==6
        self.mat = np.zeros((6,m.nq))
        for i,j in enumerate(self.lines):
            for k in range(m.tendon_adr[j],m.tendon_adr[j]+m.tendon_num[j]):
                self.mat[i,m.jnt_qposadr[m.wrap_objid[k]]] = m.wrap_prm[k]
        self.rows = []

    def before(self,i):
        import numpy as np
        ms = i*.5
        if not (3100<=ms<=3500):
            return
        p = self.p
        m,d = p.model,p.data
        x = np.maximum(0.,self.mat@d.qpos-m.tendon_lengthspring[self.lines,1])
        k = m.tendon_stiffness[self.lines]
        elastic = 500*float(k@(x*x))
        neutral = 500*float(k@(m.tendon_lengthspring[self.lines,1]**2))
        rotor = 3000e-6*float((d.qvel[m.jnt_dofadr[m.actuator_trnid[8:11,0]]]**2).sum())
        pad = 500*800*float(d.joint("thumb_compression").qpos[0])**2
        self.rows.append(dict(ms=ms,line_mJ=elastic,excess_mJ=elastic-neutral,
                              rotor_mJ=rotor,pad_mJ=pad,depth_mm=p.depth_m(65)*1000,
                              velocity_mm_s=p.velocity_m_s(65)*1000))
