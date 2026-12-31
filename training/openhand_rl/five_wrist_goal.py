"""V5 radial five-finger + yaw command proof-of-concept.

Six continuous controls: five independent tendon displacement increments and
one wrist target increment. Vertical stage is prescribed. Learned policy target
conditioning is separate from the physics and measured success predicates.
"""
from __future__ import annotations
import math
from collections import deque
import numpy as np
import gymnasium as gym
from gymnasium import spaces
import mujoco
from .model import Scenario,MAX_DRIVE,TENSION_CAP,LIFT_GOAL,smooth
from .env import MAX_DELTA,DEFAULT_CONTROL_DT
from .wrist_feasibility import ExtendedPlant,geometry,angle_between,yaw,wrap,WRIST_MAX_RATE,WRIST_RANGE,SIM_NORMAL_LIMIT

GOALS=("GRASP","HOLD","ROTATE","RELEASE")
PHASES=("close","lift","grasp_hold","hold","rotate","lower","open")
ACTION_DIM=6
N_FINGERS=5
FORCE_TARGET_SCALE=3.
MAX_WRIST_DELTA=WRIST_MAX_RATE*DEFAULT_CONTROL_DT
GOAL_LIMIT={"GRASP":5.4,"HOLD":2.5,"ROTATE":5.,"RELEASE":4.5}

class FiveWristEnv(gym.Env):
    """Sequence exercise. Simulation-only radial proxy, not anthropomorphic hand."""
    def __init__(self,dt=.002):
        super().__init__()
        if dt not in (.001,.002):raise ValueError(dt)
        self.dt=dt;self.control_dt=DEFAULT_CONTROL_DT;self.substeps=round(self.control_dt/dt)
        self.action_space=spaces.Box(-1.,1.,(6,),np.float32)
        self.observation_space=spaces.Dict({"goal":spaces.Box(0.,1.,(4,),np.float32),
          "phase":spaces.Box(0.,1.,(7,),np.float32),
          "proprio":spaces.Box(-1.,1.,(24,),np.float32),
          "force_history":spaces.Box(0.,1.,(60,),np.float32),
          "semantics":spaces.Box(-1.,1.,(696,),np.float32)})
        self._done=True
    def _obs(self,reset=False):
        n,s,_=self.plant.contacts();p=self.plant;d=p.data
        f=np.r_[n,s,self.tension]
        f+=self._rng.normal(0,self.scenario.force_noise,15)
        if self.scenario.force_dropout:f[self._rng.random(15)<self.scenario.force_dropout]=0
        f=np.clip(f/np.r_[np.full(10,12.),np.full(5,18.)],0,1).astype(np.float32)
        sem=geometry(p)
        if reset:
            self.f_hist.clear();self.sem_hist.clear()
            self.f_hist.extend([f.copy() for _ in range(4)]);self.sem_hist.extend([sem.copy() for _ in range(2)])
        else:self.f_hist.append(f);self.sem_hist.append(sem)
        measured=float(d.qpos[p.wrist_q])
        prop=np.r_[self.drive/MAX_DRIVE,self.tension/TENSION_CAP,
            d.qpos[p.stage_q]/.095,d.qvel[p.stage_v]/.12,measured/WRIST_RANGE,
            d.qvel[p.wrist_v]/WRIST_MAX_RATE,self.wcmd/WRIST_RANGE,self.target/WRIST_RANGE,
            (self.target-self.wcmd)/WRIST_RANGE,self.goal_time/GOAL_LIMIT[self.goal],self.prev_action]
        assert prop.shape==(24,)
        return {"goal":np.eye(4,dtype=np.float32)[GOALS.index(self.goal)],
            "phase":np.eye(7,dtype=np.float32)[PHASES.index(self.phase)],
            "proprio":np.clip(prop,-1,1).astype(np.float32),
            "force_history":np.concatenate(self.f_hist),"semantics":np.concatenate(self.sem_hist)}
    @property
    def goal_time(self):return self.goal_steps*self.control_dt
    @property
    def elapsed(self):return self.steps*self.control_dt
    def _begin(self,goal):
        self.goal=goal;self.phase={"GRASP":"close","HOLD":"hold","ROTATE":"rotate","RELEASE":"lower"}[goal]
        self.goal_steps=0;self.phase_start=0.;self.good_steps=0
        self.peak=0.;self.drift=0.;self.rot_slip=0.;self.min_clear=np.inf;self.drop=False;self.unsafe=False
        self.contact_s=None;self.support_s=None;self.release_pos=None
        self.anchor,self.anchor_R,self.anchor_O,_=self.plant.local_pose()
        self.wrist_start=float(self.plant.data.qpos[self.plant.wrist_q])
        self._sub_floor=0.;self._sub_min_clear=np.inf
    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed);opts=options or {}
        self.scenario=opts.get("scenario") or Scenario()
        angle=float(opts.get("angle_deg",30.))
        if abs(angle)>90 or not np.isfinite(angle):raise ValueError("goal rotation range +/-90 degrees")
        self.target=math.radians(angle)
        self._rng=np.random.default_rng(int(self.np_random.integers(2**32)))
        self.plant=ExtendedPlant(self.scenario,fingers=5,wrist=True,dt=self.dt)
        self.drive=np.zeros(5);self.tension=np.zeros(5);self.wcmd=0.;self.prev_action=np.zeros(6,np.float32)
        self.steps=0;self.goal_steps=0;self.completed=[];self._done=False
        self.f_hist=deque(maxlen=4);self.sem_hist=deque(maxlen=2)
        # settle from neutral state; excluded from command execution latency
        for _ in range(round(.25/self.dt)):
            self.tension=self.plant.command(self.drive,0.,0.);mujoco.mj_step(self.plant.model,self.plant.data)
        self._begin("GRASP")
        return self._obs(reset=True),self.info()
    def info(self,success=False,reason=None):
        p=self.plant;n,_,floor=p.contacts();loc,L,O,clear=p.local_pose()
        wrist_angle=float(p.data.qpos[p.wrist_q])
        object_delta=wrap(yaw(O)-yaw(self.anchor_O))
        return {"goal":self.goal,"phase":self.phase,"time_s":round(self.goal_time,6),
            "elapsed_s":round(self.elapsed,6),"is_success":bool(success),"failure_reason":reason,
            "completion_s":round(self.goal_time,6) if success else None,
            "contact_s":self.contact_s,"support_s":self.support_s,
            "wrist_angle_deg":math.degrees(wrist_angle),"wrist_cmd_deg":math.degrees(self.wcmd),
            "target_deg":math.degrees(self.target),"wrist_error_deg":math.degrees(abs(wrap(self.target-wrist_angle))),
            "object_delta_deg":math.degrees(object_delta),"object_goal_error_deg":math.degrees(abs(wrap(self.target-object_delta))),
            "drive_mm":(self.drive*1000).tolist(),"normal_N":n.tolist(),"peak_normal_N":float(self.peak),
            "clearance_mm":float(clear*1000),"floor_support_N":float(floor),
            "local_drift_mm":float(self.drift*1000),"local_rotation_slip_deg":math.degrees(self.rot_slip),
            "drop":bool(self.drop),"unsafe":bool(self.unsafe),"completed_goals":[dict(x) for x in self.completed]}
    def step(self,action):
        if self._done:raise RuntimeError("reset")
        a=np.asarray(action,np.float32)
        if a.shape!=(6,) or not np.isfinite(a).all():raise ValueError("six finite actuator increments required")
        a=a.clip(-1,1);p=self.plant;d=p.data;t=self.goal_time
        old=self.drive.copy();desired=np.clip(old+a[:5]*MAX_DELTA,0,MAX_DRIVE)
        oldw=self.wcmd
        # Outside ROTATE wrist is locked at last achieved command; no accidental wrist movement.
        neww=float(np.clip(oldw+a[5]*MAX_WRIST_DELTA,-WRIST_RANGE,WRIST_RANGE)) if self.goal=="ROTATE" else oldw
        self._sub_floor=0.;self._sub_min_clear=np.inf
        for j in range(self.substeps):
            now=t+(j+1)*self.dt
            if self.phase=="close":stage=0.
            elif self.phase=="lift":stage=LIFT_GOAL*smooth((now-self.phase_start)/1.3)
            elif self.phase=="lower":stage=LIFT_GOAL*(1-smooth(now/1.3))
            elif self.phase=="open":stage=0.
            else:stage=LIFT_GOAL
            self.drive=old+(desired-old)*(j+1)/self.substeps;self.wcmd=oldw+(neww-oldw)*(j+1)/self.substeps
            self.tension=p.command(self.drive,stage,self.wcmd)
            mujoco.mj_step(p.model,d)
            if not np.isfinite(d.qpos).all():raise FloatingPointError("nonfinite physics")
            n,_,floor=p.contacts();self.peak=max(self.peak,float(n.sum()));loc,L,O,clear=p.local_pose()
            self._sub_floor=max(self._sub_floor,float(floor));self._sub_min_clear=min(self._sub_min_clear,clear)
            if self.phase in ("grasp_hold","hold","rotate"):
                self.drift=max(self.drift,float(np.linalg.norm(loc-self.anchor)))
                self.rot_slip=max(self.rot_slip,angle_between(self.anchor_R,L))
        self.drive=desired;self.wcmd=neww;self.steps+=1;self.goal_steps+=1;self.prev_action=a
        n,_,floor=p.contacts();loc,L,O,clear=p.local_pose();stage_z=float(d.qpos[p.stage_q]);at=self.goal_time
        wrist_angle=float(d.qpos[p.wrist_q])
        good_contact=np.count_nonzero(n>.15)>=4 and n.sum()>=1.5
        success=False;failure=None;reward=-.02
        if self.peak>SIM_NORMAL_LIMIT:self.unsafe=True;failure="excess_force"
        if self.goal=="GRASP":
            if self.phase=="close":
                self.good_steps=self.good_steps+1 if good_contact else 0
                reward+=.1*min(float(n.sum())/4.5,1.)
                if self.good_steps>=3:
                    self.contact_s=round(at,6);self.phase="lift";self.phase_start=at;reward+=2.
            elif self.phase=="lift":
                reward+=.12*min(max(0.,clear)/max(stage_z,.01),1.)
                if at-self.phase_start>=1.7:
                    if clear>.008 and self._sub_floor<=.02 and good_contact:
                        self.phase="grasp_hold";self.phase_start=at;self.anchor,self.anchor_R,self.anchor_O,_=p.local_pose()
                        self.drift=0.;self.rot_slip=0.
                    else:failure="no_lift_or_ground_support"
            elif self.phase=="grasp_hold":
                if self._sub_min_clear<=.008 or self._sub_floor>.02:self.drop=True;failure="drop"
                elif self.drift>=.003:failure="grasp_drift"
                elif at-self.phase_start>=.25:success=True
        elif self.goal in ("HOLD","ROTATE"):
            if self._sub_min_clear<=.008 or self._sub_floor>.02:self.drop=True;failure="drop"
            elif self.drift>=.003 or self.rot_slip>=math.radians(8):failure="hold_drift" if self.goal=="HOLD" else "rotation_slip"
            elif self.goal=="HOLD" and at>=2.:success=True
            elif self.goal=="ROTATE":
                object_delta=wrap(yaw(O)-yaw(self.anchor_O))
                wrist_good=abs(wrap(self.target-wrist_angle))<math.radians(3)
                object_good=abs(wrap(self.target-object_delta))<math.radians(5)
                stable=wrist_good and object_good and abs(d.qvel[p.wrist_v])<math.radians(12)
                self.good_steps=self.good_steps+1 if stable else 0
                if self.good_steps>=4:success=True
        else:
            if self.phase=="lower":
                if self._sub_floor>.02 and stage_z>.015:self.drop=True;failure="premature_ground_impact"
                elif stage_z>.015 and (float(n.sum())<.1 or clear<.008):self.drop=True;failure="airborne_release"
                elif at>=1.3 and floor>.02 and clear<.003 and stage_z<.015:
                    self.phase="open";self.phase_start=at;self.support_s=round(at,6);self.release_pos=p.pose()[0].copy();reward+=2.
            elif self.phase=="open":
                obj=p.pose()[0]
                if floor<=.02 or clear>.003 or np.linalg.norm(obj-self.release_pos)>.015:
                    self.unsafe=True;failure="unstable_release"
                good=np.max(self.drive)<=.001 and n.sum()<.1 and floor>.02 and clear<.003
                self.good_steps=self.good_steps+1 if good else 0
                if self.good_steps>=4:success=True
        if at>=GOAL_LIMIT[self.goal]-1e-9 and not success:failure=failure or "timeout"
        if failure:success=False;reward-=8.
        elif success:reward+=8.
        if success or failure:
            rec=self.info(success,failure);rec.pop("completed_goals")
            self.completed.append(rec)
            if success and self.goal!="RELEASE":
                nxt=GOALS[GOALS.index(self.goal)+1];self._begin(nxt)
            else:self._done=True
        return self._obs(),float(reward),self._done,False,self.info(success,failure)
    def close(self):self.plant=None

def teacher_targets(o,release_force=5.5,release_compensation=0.):
    """Target setpoints + normalized wrist rate; no hidden scenario parameters."""
    g=int(np.argmax(o["goal"]));ph=int(np.argmax(o["phase"]))
    total=(4.5,6.5,6.5,release_force)[g]
    # Local geometry feedback from two semantic samples: front vertical center.
    sem=o["semantics"];dz=(sem[348+2]-sem[2])*.15
    if g in (1,2):total+=.25*float(np.clip(-dz/.0004,0,1))
    if g==3 and ph==5:total+=release_compensation*float(np.clip(-dz/.0003,0,1))
    f=np.full(5,total/5/FORCE_TARGET_SCALE,dtype=np.float32)
    d=np.full(5,0. if ph==6 else .014/MAX_DRIVE,dtype=np.float32)
    err=float(o["proprio"][16])*WRIST_RANGE
    # proprio[16] is desired wrist angle minus command normalized; rate tapers at target.
    rate=float(np.clip(4*err/WRIST_MAX_RATE,-1,1)) if g==2 else 0.
    return np.r_[f,d,np.float32(rate)].astype(np.float32)

def servo(o,t):
    f=o["force_history"][-15:-10]*12.;d=o["proprio"][:5]*MAX_DRIVE;ph=int(np.argmax(o["phase"]))
    use_drive=(ph==6)|((ph==0)&(f<.15))
    vals=np.where(use_drive,(t[5:10]*MAX_DRIVE-d)/MAX_DELTA,.0004*(t[:5]*FORCE_TARGET_SCALE-f)/MAX_DELTA)
    return np.r_[np.clip(vals,-1,1),np.clip(t[10],-1,1)].astype(np.float32)
