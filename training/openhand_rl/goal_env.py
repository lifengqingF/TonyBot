"""V3 command-conditioned semantic/force control, with independent scripted vertical stage.

The tendon actuator is learned. The vertical stage is not. Reward/assessment may
use simulation truth; the policy receives only goal, phase, six-view geometry,
proprioception and noisy force history. Training/evaluation remain simulation only.
"""
from __future__ import annotations
from dataclasses import replace
import numpy as np
import gymnasium as gym
from gymnasium import spaces
import mujoco
from .env import OpenHandEnv, MAX_DELTA, DEFAULT_CONTROL_DT
from .model import (Scenario, sample_scenario, drive_motor, smooth, reference_drive,
                    LIFT_GOAL, MAX_DRIVE, TENSION_CAP)
GOALS = ("GRASP", "HOLD", "RELEASE")
PHASES = ("close", "lift", "hold", "lower", "open")
MAX_FORCE = 12.0  # simulation experimental guard; not a hardware safety limit
HOLD_SECONDS = 2.0
STAGE_SECONDS = 1.3
STAGE_SETTLE_SECONDS = .4
GOAL_LIMITS = {"GRASP": 5.4, "HOLD": 2.5, "RELEASE": 4.5}

class InvalidStart(RuntimeError):
    """Reference preparation did not produce a physically held object."""

def contact_ready(n):
    return bool((n[:2]>.15).any() and (n[2:]>.15).any() and n.sum()>=1.0)

class GoalEnv(OpenHandEnv):
    def __init__(self, *, curriculum="easy", default_goal=None, sequence=False, sequence_probability=0.):
        super().__init__(mode="semantic_force", randomize=False)
        if curriculum not in ("easy","mixed","full"):raise ValueError(curriculum)
        if default_goal is not None and default_goal not in GOALS:raise ValueError(default_goal)
        self.curriculum=curriculum;self.default_goal=default_goal;self.always_sequence=sequence;self.sequence=sequence
        if not 0<=sequence_probability<=1:raise ValueError(sequence_probability)
        self.sequence_probability=sequence_probability
        self.observation_space=spaces.Dict({**self.observation_space.spaces,
            "goal":spaces.Box(0.,1.,(3,),np.float32),
            "phase":spaces.Box(0.,1.,(5,),np.float32)})
        self.goal="GRASP";self.phase="close";self.goal_steps=0
    @property
    def goal_elapsed(self):return self.goal_steps*self.control_dt
    def _obs(self,reset=False):
        o=super()._obs(reset)
        # Time is relative to the requested command, not to reset preparation.
        o["proprio"][0]=min(1.,self.goal_elapsed/GOAL_LIMITS[self.goal])
        o["goal"]=np.eye(3,dtype=np.float32)[GOALS.index(self.goal)]
        o["phase"]=np.eye(5,dtype=np.float32)[PHASES.index(self.phase)]
        return o
    def _choose_scenario(self):
        if self.curriculum=="easy" or (self.curriculum=="mixed" and self.np_random.random()<.65):
            return Scenario(friction=float(self.np_random.uniform(.75,1.05)),
                mass=float(self.np_random.uniform(.075,.125)),
                radius=float(self.np_random.uniform(.029,.031)),
                offset_x=float(self.np_random.uniform(-.001,.001)),
                offset_y=float(self.np_random.uniform(-.001,.001)),
                force_noise=.015)
        return sample_scenario(self.np_random)
    def _physics(self,desired,stage_fn):
        p=self.plant;old=self.command
        for j in range(self.substeps):
            self.command=old+(desired-old)*(j+1)/self.substeps
            self.tension=drive_motor(p.data,self.command,stage_fn(j))
            mujoco.mj_step(p.model,p.data)
            if not np.isfinite(p.data.qpos).all() or not np.isfinite(p.data.qvel).all():
                raise FloatingPointError("MuJoCo non-finite state")
            n,_,floor=p.contacts(); self.peak_normal=max(self.peak_normal,float(n.sum()))
            self._sub_floor=max(self._sub_floor,float(floor))
            _,_,clear=p.pose()
            if clear is not None:self._sub_min_clear=min(self._sub_min_clear,clear)
        self.command=desired
    def _prepare_held(self):
        # Real simulation from the open state, no teleport or fabricated force/pose.
        for k in range(round(3.4/self.control_dt)):
            t=k*self.control_dt
            desired=float(np.clip(reference_drive(t+self.control_dt),
                 self.command-MAX_DELTA,self.command+MAX_DELTA))
            self._sub_floor=0.;self._sub_min_clear=np.inf
            self._physics(desired,lambda j:LIFT_GOAL*smooth((t+(j+1)*self.dt-1.7)/STAGE_SECONDS))
        _,_,clear=self.plant.pose();n,_,floor=self.plant.contacts()
        if clear is None or clear<=.008 or floor>.02 or not contact_ready(n):
            raise InvalidStart("reference did not lift the object")
    def _begin(self,goal):
        self.goal=goal;self.goal_steps=0;self._done=False
        self.phase={"GRASP":"close","HOLD":"hold","RELEASE":"lower"}[goal]
        self.phase_start=0.;self.contact_steps=0;self.stable_steps=0
        self.stage_start=float(self.plant.data.ctrl[0])
        self.peak_normal=0.;self._sub_floor=0.;self._sub_min_clear=np.inf
        self.hold_floor=False;self.hold_max=0.;self.min_hold_clear=np.inf
        self.dropped=False;self.unsafe=False;self.contact_at=None;self.support_at=None;self.airborne=goal!="GRASP"
        self.completed=[] if goal=="GRASP" else self.completed
        obj,palm,clear=self.plant.pose()
        self.start_rel=None if obj is None else obj-palm
        self.hold_rel=self.start_rel
        self.base_rel=self.start_rel
        self.prev_clear=max(0.,clear or 0.)
        self.prev_normal=float(self.plant.contacts()[0].sum())
        self.prev_command=self.command
        self.last_relative=None if obj is None else obj-palm
        self.max_slip=0.;self.release_pos=None
    def reset(self,*,seed=None,options=None):
        gym.Env.reset(self,seed=seed)
        opts=options or {};self.completed=[]
        self.sequence=self.always_sequence or (self.sequence_probability>0 and self.np_random.random()<self.sequence_probability)
        goal=opts.get("goal",self.default_goal or ("GRASP" if self.sequence else self.np_random.choice(GOALS)))
        if goal not in GOALS:raise ValueError(goal)
        self.goal=goal;self.goal_steps=0;self.phase="close"
        for _ in range(8):
            scenario=opts.get("scenario") or self._choose_scenario()
            super().reset(options={"scenario":scenario})
            if goal!="GRASP":
                try:self._prepare_held()
                except InvalidStart:
                    if "scenario" in opts:raise
                    continue
            else:
                # Physically settle before timing the commanded action.
                for _ in range(5):
                    self._sub_floor=0.;self._sub_min_clear=np.inf
                    self._physics(0.,lambda j:0.)
            self._begin(goal);self._forces.clear();self._semantics.clear()
            return self._obs(reset=True),self.info()
        raise InvalidStart("no feasible sampled held state in 8 attempts")
    def info(self,success=False,reason=None):
        n,_,floor=self.plant.contacts();_,_,clear=self.plant.pose()
        return {"goal":self.goal,"phase":self.phase,"is_success":bool(success),
            "failure_reason":reason,"time_s":round(self.goal_elapsed,6),
            "completion_s":round(self.goal_elapsed,6) if success else None,
            "contact_s":self.contact_at,"support_s":self.support_at,
            "stage_position_m":float(self.plant.data.qpos[self.plant.stage_q]),
            "drive_m":float(self.command),"tension_N":float(self.tension),
            "normal_sum_N":float(n.sum()),"floor_support_N":float(floor),
            "clearance_m":clear,"peak_normal_N":float(self.peak_normal),
            "max_slip_m":float(self.max_slip),"hold_drift_m":float(self.hold_max),
            "drop":bool(self.dropped),"unsafe":bool(self.unsafe),
            "completed_goals":[dict(x) for x in self.completed]}
    def step(self,action):
        if self._done:raise RuntimeError("Reset after termination")
        a=np.asarray(action,dtype=np.float32)
        if a.shape!=(1,) or not np.isfinite(a).all():raise ValueError("Expected one finite motor action")
        a=float(np.clip(a[0],-1,1)); old=self.command
        desired=float(np.clip(old+a*MAX_DELTA,0.,MAX_DRIVE))
        t=self.goal_elapsed; p=self.plant
        def stage(j):
            now=t+(j+1)*self.dt
            if self.phase=="close":return 0.
            if self.phase=="lift":return LIFT_GOAL*smooth((now-self.phase_start)/STAGE_SECONDS)
            if self.phase=="hold":return LIFT_GOAL
            if self.phase=="lower":return self.stage_start*(1-smooth((now-self.phase_start)/STAGE_SECONDS))
            return 0.
        self._sub_floor=0.;self._sub_min_clear=np.inf
        self._physics(desired,stage);self.goal_steps+=1;self.steps+=1;self.prev_action=a
        n,_,floor=p.contacts();obj,palm,clear=p.pose();clear=max(0.,clear or 0.)
        normal=float(n.sum());at=self.goal_elapsed;z=float(p.data.qpos[p.stage_q])
        rel=None if obj is None else obj-palm
        if rel is not None and self.last_relative is not None:
            self.max_slip=max(self.max_slip,float(np.linalg.norm(rel-self.last_relative)))
        self.last_relative=rel
        success=False;failure=None;reward=-.02
        if self.peak_normal>MAX_FORCE:
            self.unsafe=True;failure="excess_force"
        if self.goal=="GRASP":
            if self.phase=="close":
                reward+=.12*min(normal/3.0,1)+.15*(min(normal,3)-min(self.prev_normal,3))
                self.contact_steps=self.contact_steps+1 if contact_ready(n) else 0
                if self.contact_steps>=2:
                    self.contact_at=round(at,6);self.phase="lift";self.phase_start=at;self.base_rel=rel
                    reward+=2.
            elif self.phase=="lift":
                reward+=3.*(clear-self.prev_clear)/LIFT_GOAL+.10*min(clear/max(z,.01),1.)
                if self.airborne and (clear<=.008 or self._sub_floor>.02):
                    self.dropped=True;failure="drop"
                self.airborne|=clear>.008 and self._sub_floor<=.02
                if at-self.phase_start>=STAGE_SECONDS+STAGE_SETTLE_SECONDS:
                    if clear>.008 and self._sub_floor<=.02 and contact_ready(n):
                        self.phase="hold";self.phase_start=at;self.hold_rel=rel
                    else:failure="no_lift_or_ground_support"
            elif self.phase=="hold":
                drift=np.inf if rel is None else np.linalg.norm(rel-self.hold_rel)
                self.hold_max=max(self.hold_max,float(drift))
                if self._sub_min_clear<=.008 or self._sub_floor>.02:self.dropped=True;failure="drop"
                elif self.hold_max>=.003:failure="hold_drift"
                elif self.base_rel is not None and np.linalg.norm(rel-self.base_rel)>=.015:failure="relative_slip"
                elif at-self.phase_start>=.25:success=True
                reward+=.2
        elif self.goal=="HOLD":
            drift=np.inf if rel is None else np.linalg.norm(rel-self.hold_rel)
            self.hold_max=max(self.hold_max,float(drift));self.min_hold_clear=min(self.min_hold_clear,self._sub_min_clear)
            if self._sub_min_clear<=.008 or self._sub_floor>.02:self.dropped=True;failure="drop"
            elif self.hold_max>=.003:failure="hold_drift"
            elif at>=HOLD_SECONDS:success=True
            reward+=.20-.10*min(self.hold_max/.003,2.)
        else:
            # Lowering remains scripted. Never release an unsupported elevated object.
            if self.phase=="lower":
                if self._sub_floor>.02 and z>.015:self.dropped=True;failure="premature_ground_impact"
                elif z>.015 and (normal<.1 or clear<.008):self.dropped=True;failure="airborne_release"
                elif at>=STAGE_SECONDS and floor>.02 and clear<.003 and z<.015:
                    self.support_at=round(at,6);self.phase="open";self.phase_start=at;self.release_pos=obj.copy()
                    reward+=2.
                reward+=.12 if contact_ready(n) else -.1
            elif self.phase=="open":
                drift=np.inf if obj is None else np.linalg.norm(obj-self.release_pos)
                if floor<=.02 or clear>.003 or drift>.015:
                    self.unsafe=True;failure="unstable_release"
                good=self.command<=.001 and normal<.1 and floor>.02 and clear<.003
                self.stable_steps=self.stable_steps+1 if good else 0
                reward+=.18*(old-self.command)/MAX_DELTA+.08*(1-min(normal/3.,1.))
                if self.stable_steps>=4:success=True
        self.prev_clear=clear;self.prev_normal=normal
        reward-=.003*a*a+.015*(normal/MAX_FORCE)**2
        if at>=GOAL_LIMITS[self.goal]-1e-9 and not success:failure=failure or "timeout"
        if failure:
            success=False;reward-=8.
        elif success:reward+=8.
        if success or failure:
            rec=self.info(success,failure);self.completed.append({k:rec[k] for k in ("goal","is_success","completion_s","contact_s","support_s","peak_normal_N","max_slip_m","hold_drift_m","drop","unsafe","failure_reason")})
            if success and self.sequence and self.goal!="RELEASE":
                next_goal=GOALS[GOALS.index(self.goal)+1];self._begin(next_goal)
                rec["completed_goals"]=[dict(x) for x in self.completed]
                return self._obs(),float(reward),False,False,rec
            self._done=True
        return self._obs(),float(reward),self._done,False,self.info(success,failure)

def expert(env,obs,method="force"):
    """Feedback baseline uses only exposed force history, phase and motor command.
    Fast reference raises the tendon command toward a small fixed target or a
    noisy normal-force setpoint; release opens only when the stage phase permits.
    """
    f=float(obs["force_history"][-9:-5].sum()*12.)
    drive=float(obs["proprio"][1])*MAX_DRIVE
    if env.phase=="open":target=0.
    elif method=="fixed":target=.016
    else:
        target=np.clip(drive+.0004*(4.5-f),0.,.020)
        if env.phase=="close" and f<1.:target=max(target,.016)
    return np.array([np.clip((target-drive)/MAX_DELTA,-1.,1.)],dtype=np.float32)
