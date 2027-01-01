"""Evaluator-only current replay. Never connected to command or scoring."""
import copy
import mujoco as mj
import numpy as np


class Replay:
    def __init__(self,p):
        self.rigs = []
        self.tick = 0
        self.results = []
        for scale in (1,2,4):
            m = copy.copy(p.model)
            d = mj.MjData(m)
            for field in ("qpos","qvel","act","qacc_warmstart"):
                getattr(d,field)[:] = getattr(p.data,field)
            m.opt.timestep /= scale
            if scale>1:
                m.opt.tolerance = min(m.opt.tolerance,1e-12)
                m.opt.iterations = max(m.opt.iterations,100)
            pairs = [(m.geom(n+"_pad").id,m.geom("piano_key_%d_surface_0"%k).id)
                     for n,k in (("little",48),("ring",52),("index",55))]
            row = dict(dt_ms=m.opt.timestep*1000,tol=m.opt.tolerance,
                       iterations=m.opt.iterations,spans=[[],[],[]],gaps=[[],[],[]],
                       max_joint_delta=0.)
            self.rigs.append((scale,m,d,pairs,row))
            self.results.append(row)

    def sample(self,p):
        if self.tick>=3300:
            return
        for scale,m,d,pairs,row in self.rigs:
            d.ctrl[:] = p.data.ctrl
            for j in range(scale):
                mj.mj_step(m,d)
                step = scale*self.tick+j
                if self.tick<2100:
                    continue
                seen = {tuple(sorted(c.geom)) for c in d.contact}
                for i,pair in enumerate(pairs):
                    spans = row["spans"][i]
                    if tuple(sorted(pair)) in seen:
                        if not spans or spans[-1][1]!=step-1:
                            spans.append([step,step])
                        else:
                            spans[-1][1] = step
                    elif spans:
                        gap = mj.mj_geomDistance(m,d,*pair,.02,None)*1000
                        row["gaps"][i].append([step,float(gap)])
            row["max_joint_delta"] = max(row["max_joint_delta"],float(np.max(abs(d.qpos-p.data.qpos))))
        self.tick += 1
