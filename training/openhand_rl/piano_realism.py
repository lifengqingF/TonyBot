"""R0 configurable sim-to-real stress plant; parameters are assumptions, not calibration.

Force/torque-speed envelopes, inertia and gravity, stiction, effective series
compliance and lost motion, finite commands, delayed/quantized noisy observations.
The nominal plant remains unchanged. This is not a literal routed finger tendon
transmission or proof of real-hardware performance.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
from collections import deque
import numpy as np,mujoco
from .piano_tendon_scale import TendonPiano
from .piano_p4 import FINGERS,THUMB_OPPOSITION_LIMIT,SPLAY_LIMIT,thumb_ik,ik
import math

@dataclass(frozen=True)
class Realism:
    mass:float=1.1
    finger_torque:float=.88
    carriage_force:float=.90
    friction_nm:float=.001
    compliance:float=.85
    backlash_rad:float=.003
    gravity_comp:float=.90
    command_delay_ms:int=4
    sensor_delay_ms:int=4
    command_tau_ms:float=3.
    angular_speed_rad_s:float=14.
    carriage_speed_m_s:float=.45
    yaw_speed_rad_s:float=4.
    encoder_step_rad:float=.001
    encoder_noise_rad:float=.0004
    force_noise_N:float=.008
    pose_noise_m:float=.00015

    @classmethod
    def sample(cls,rng):
        return cls(mass=float(rng.uniform(.9,1.2)),finger_torque=float(rng.uniform(.75,.95)),
            carriage_force=float(rng.uniform(.8,.98)),friction_nm=float(rng.uniform(.0006,.0016)),
            compliance=float(rng.uniform(.72,.94)),backlash_rad=float(rng.uniform(.001,.005)),
            gravity_comp=float(rng.uniform(.75,.95)),command_delay_ms=int(rng.integers(2,7)),
            sensor_delay_ms=int(rng.integers(2,7)),command_tau_ms=float(rng.uniform(2,5)),
            angular_speed_rad_s=float(rng.uniform(10,18)),carriage_speed_m_s=float(rng.uniform(.35,.55)),
            yaw_speed_rad_s=float(rng.uniform(3.5,5.5)),encoder_step_rad=.001,
            encoder_noise_rad=float(rng.uniform(.0003,.0007)),force_noise_N=float(rng.uniform(.005,.015)),
            pose_noise_m=float(rng.uniform(.0001,.00025)))

class RealisticTendonPiano(TendonPiano):
    def __init__(self,params,*,roll_net,profile=Realism(),seed=0):
        self.profile=profile;self.rng=np.random.default_rng(seed);self.active=False
        super().__init__(params,roll_net=roll_net)
        m=self.model
        hand_bodies=[i for i in range(1,m.nbody) if m.body(i).name.startswith(('finger_','moving_palm','wrist_carriage'))]
        m.body_mass[hand_bodies]*=profile.mass;m.body_inertia[hand_bodies]*=profile.mass
        m.body_gravcomp[hand_bodies]=profile.gravity_comp
        self.act=np.array([*self.pa,*[a for d in FINGERS for a in self.fa[d]]],int)
        self.vel=np.array([*self.pv,*[a for d in FINGERS for a in self.fv[d]]],int)
        m.dof_frictionloss[self.vel[4:]]+=profile.friction_nm
        m.dof_damping[self.vel[4:]]*=1.15
        # Series compliance surrogate: effective stiffness of transmission and
        # joint combined; existing joint-position actuator remains a surrogate.
        fa=self.act[4:]
        m.actuator_gainprm[fa,0]*=profile.compliance
        m.actuator_biasprm[fa,1]*=profile.compliance
        m.actuator_biasprm[fa,2]*=np.sqrt(profile.compliance)
        m.actuator_forcerange[fa]*=profile.finger_torque
        m.actuator_forcerange[self.act[:4]]*=profile.carriage_force
        self.base_limits=m.actuator_forcerange[self.act].copy()
        self.speed=np.r_[np.full(3,profile.carriage_speed_m_s),profile.yaw_speed_rad_s,
                         np.full(len(self.act)-4,profile.angular_speed_rad_s)]
        self.cmd_fifo=deque(maxlen=profile.command_delay_ms+1);self.obs_fifo=deque(maxlen=profile.sensor_delay_ms+1)
        self.energy=0.;self.peak_power=0.;self.max_speed_ratio=0.;self.slew_samples=0;self.torque_speed_samples=0
        mujoco.mj_setConst(m,self.data)

    def start_realism(self):
        self.filtered=self.data.ctrl[self.act].copy()
        self.cmd_fifo.clear();self.obs_fifo.clear()
        for _ in range(self.cmd_fifo.maxlen):self.cmd_fifo.append(self.filtered.copy())
        snap=self._snapshot()
        for _ in range(self.obs_fifo.maxlen):self.obs_fifo.append(snap)
        self.active=True

    def _snapshot(self):
        return dict(q=self.data.qpos.copy(),v=self.data.qvel.copy(),tip=self.data.site_xpos.copy(),
                    root=self.data.xpos.copy(),rotation=self.data.xmat[self.palm_body].reshape(3,3).copy(),
                    force=dict(self._contact),depth={n:self.depth_m(n) for n in self.notes},
                    velocity={n:self.velocity_m_s(n) for n in self.notes})

    def measure(self,d,n):
        s=self.obs_fifo[0] if self.active else self._snapshot();p=self.profile
        q=s['q'][self.flex_q[d]].copy();q+=self.rng.normal(0,p.encoder_noise_rad,len(q))
        q=np.round(q/p.encoder_step_rad)*p.encoder_step_rad
        return (q,s['v'][self.flex_v[d]].copy()+self.rng.normal(0,.03,len(q)),
                float(s['tip'][self.tip[d],2]+self.rng.normal(0,p.pose_noise_m)),
                max(0.,s['depth'][n]+self.rng.normal(0,p.pose_noise_m)),
                s['velocity'][n],max(0.,s['force'][n]+self.rng.normal(0,p.force_noise_N)))

    def inverse(self,d,target,pose=None):
        if not self.active or pose is not None:return super().inverse(d,target,pose)
        s=self.obs_fifo[0];R=s['rotation'];root=s['root'][self.roots[d]]+self.rng.normal(0,self.profile.pose_noise_m,3)
        local=R.T@(np.asarray(target)-root);angle=math.atan2(-local[0],local[1]);distance=float(np.linalg.norm(local[:2]))
        if self.is_thumb(d):
            if abs(angle)>THUMB_OPPOSITION_LIMIT:raise ValueError('realistic thumb opposition unreachable')
            q=thumb_ik(distance,float(local[2]),0.);return np.r_[angle,q[0],0.,q[1:]]
        if abs(angle)>SPLAY_LIMIT:raise ValueError('realistic splay unreachable')
        return np.r_[angle,ik(distance,float(local[2]),base_y=0.,base_z=0.)]

    def step(self,*args,**kwargs):
        if not self.active:return super().step(*args,**kwargs)
        p=self.profile;d=self.data
        desired=d.ctrl[self.act].copy();self.cmd_fifo.append(desired)
        target=self.cmd_fifo[0].copy()
        # Lost motion represented as play in joint-side command; x/y/z and yaw
        # do not inherit finger tendon play.
        delta=target[4:]-self.filtered[4:]
        target[4:]=self.filtered[4:]+np.sign(delta)*np.maximum(0.,np.abs(delta)-p.backlash_rad)
        raw=(target-self.filtered)*(1-np.exp(-self.dt/(p.command_tau_ms*.001)))
        lim=self.speed*self.dt;self.slew_samples+=int(np.count_nonzero(abs(raw)>lim))
        self.filtered+=np.clip(raw,-lim,lim)
        d.ctrl[self.act]=self.filtered
        vel=d.qvel[self.vel];ratio=np.abs(vel)/self.speed
        self.max_speed_ratio=max(self.max_speed_ratio,float(np.max(ratio)))
        # Linear motor torque-speed envelope: opposing/braking torque remains.
        ranges=self.base_limits.copy();available=np.clip(1.-ratio,0.,1.)
        ranges[:,1]*=np.where(vel>0,available,1.)
        ranges[:,0]*=np.where(vel<0,available,1.)
        self.torque_speed_samples+=int(np.count_nonzero(available<.999))
        self.model.actuator_forcerange[self.act]=ranges
        events=super().step(*args,**kwargs)
        power=float(np.sum(np.abs(d.actuator_force[self.act]*d.qvel[self.vel])))
        self.energy+=power*self.dt;self.peak_power=max(self.peak_power,power)
        self.obs_fifo.append(self._snapshot())
        # Preserve requested commands separately from the filtered applied
        # commands; the next control tick changes requests in the normal API.
        d.ctrl[self.act]=desired
        return events

    def realism_report(self):
        return dict(profile=asdict(self.profile),mechanical_energy_J=self.energy,peak_mechanical_power_W=self.peak_power,
                    max_actual_speed_ratio=self.max_speed_ratio,slew_limited_actuator_samples=self.slew_samples,
                    torque_speed_limited_actuator_samples=self.torque_speed_samples,
                    caveats=['assumed not calibrated','finger transmission compliance/play surrogate, not routed pull-only tendons',
                             'simulated encoder/force noise and delay; no physical sensor hardware',
                             'mechanical energy is not electrical battery energy'])
