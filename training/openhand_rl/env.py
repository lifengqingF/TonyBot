"""Gymnasium environment: real MuJoCo dynamics, simulated camera and force feedback."""
from __future__ import annotations
from collections import deque
from dataclasses import asdict
import gymnasium as gym
from gymnasium import spaces
import numpy as np
import mujoco

from .model import (Plant, Scenario, sample_scenario, CAMERAS, DURATION, HOLD_START,
                    LIFT_START, LIFT_GOAL, MAX_DRIVE, TENSION_CAP, stage_command, drive_motor)

from .semantic import plant_features, FEATURES_PER_VIEW

MODES=("vision_force","vision","semantic_force","semantic","force","proprio","state")
DEFAULT_CONTROL_DT=.05
MAX_DELTA=.00125 # 25 mm/s assumed command slew limit, not a hardware limit
HISTORY=4

class OpenHandEnv(gym.Env):
    """One motor action per 50 ms. Physics step is 2 ms (or 1 ms)."""
    metadata={"render_modes":["rgb_array"],"render_fps":20}
    def __init__(self, *, mode="vision_force", views=CAMERAS, image_size=64, image_history=2,
                 dt=.002, control_dt=DEFAULT_CONTROL_DT, randomize=True,
                 render_mode=None):
        super().__init__()
        if mode not in MODES:raise ValueError(f"mode must be one of {MODES}")
        views=tuple(views)
        if len(set(views))!=len(views) or not views or any(v not in CAMERAS for v in views):
            raise ValueError("Select distinct recognized camera views.")
        if dt not in (.001,.002) or not np.isclose(control_dt/dt,round(control_dt/dt)) or not np.isclose(DURATION/control_dt,round(DURATION/control_dt)):
            raise ValueError("Use a supported physical step and a control step dividing 5.4 s.")
        if image_size not in (48,64,96) or image_history not in (1,2):
            raise ValueError("image_size must be 48,64,96; image_history 1 or 2.")
        self.mode=mode;self.views=views;self.image_size=image_size;self.image_history=image_history
        self.dt=dt;self.control_dt=control_dt;self.substeps=round(control_dt/dt)
        self.max_steps=round(DURATION/control_dt);self.randomize=randomize;self.render_mode=render_mode
        self.has_vision=mode in ("vision_force","vision");self.has_semantics=mode in ("semantic_force","semantic");self.has_force=mode in ("vision_force","semantic_force","force","state")
        self.action_space=spaces.Box(-1.,1.,(1,),dtype=np.float32)
        d={"proprio":spaces.Box(-1.,1.,shape=(5,),dtype=np.float32)}
        if self.has_force:d["force_history"]=spaces.Box(0.,1.,shape=(HISTORY*9,),dtype=np.float32)
        if self.has_vision:
            d["images"]=spaces.Box(0,255,shape=(len(views)*3*image_history,image_size,image_size),dtype=np.uint8)
        if self.has_semantics:d["semantics"]=spaces.Box(-1.,1.,shape=(len(views)*FEATURES_PER_VIEW*image_history,),dtype=np.float32)
        if mode=="state":d["privileged"]=spaces.Box(-1.,1.,shape=(15,),dtype=np.float32)
        self.observation_space=spaces.Dict(d)
        self.plant=None;self.renderer=None;self._done=True
        self._forces=deque(maxlen=HISTORY);self._images=deque(maxlen=image_history);self._semantics=deque(maxlen=image_history)
        self._latest_rgb=None
    @property
    def elapsed(self):return self.steps*self.control_dt
    def _sensor(self):
        # Simulated per-finger normal/shear magnitude and common tendon tension.
        # Actual hardware needs sensors/calibration; no true friction/mass/pose is fed to the actor.
        n,s,_=self.plant.contacts()
        f=np.concatenate([n,s,[self.tension]])
        if self.scenario.force_noise:
            f+=self._force_rng.normal(0,self.scenario.force_noise,size=9)
        if self.scenario.force_dropout:
            f[self._force_rng.random(9)<self.scenario.force_dropout]=0
        return np.clip(f/np.array([12.]*8+[TENSION_CAP]),0,1).astype(np.float32)
    def _camera_frames(self):
        imgs=[]
        for name in self.views:
            # The bottom view is a virtual camera looking through a clear support surface.
            # Only the floor tessellation is hidden; no translucent palm or solver annotations.
            option=mujoco.MjvOption()
            option.sitegroup[:]=0
            if name=="bottom":option.geomgroup[3]=0
            self.renderer.update_scene(self.plant.data,camera=name,scene_option=option)
            rgb=self.renderer.render().copy()
            if self.scenario.vision_noise:
                rgb=np.clip(rgb.astype(np.float32)+self._vision_rng.normal(0,self.scenario.vision_noise,rgb.shape),0,255).astype(np.uint8)
            imgs.append(rgb)
        self._latest_rgb=imgs
        return np.ascontiguousarray(np.concatenate([rgb.transpose(2,0,1) for rgb in imgs],axis=0))
    def _obs(self,reset=False):
        p=self.plant;d=p.data
        prop=np.clip(np.array([self.elapsed/DURATION, self.command/MAX_DRIVE, d.qpos[p.stage_q]/.095,
                              d.qvel[p.stage_v]/.12, self.prev_action],dtype=np.float32),-1,1)
        obs={"proprio":prop}
        if self.has_force:
            f=self._sensor()
            if reset:self._forces.extend(f.copy() for _ in range(HISTORY))
            else:self._forces.append(f)
            obs["force_history"]=np.concatenate(tuple(self._forces)).astype(np.float32)
        if self.has_vision:
            im=self._camera_frames()
            if reset:self._images.extend(im.copy() for _ in range(self.image_history))
            else:self._images.append(im)
            obs["images"]=np.ascontiguousarray(np.concatenate(tuple(self._images),axis=0))
        if self.has_semantics:
            sem=plant_features(self.plant,self.views)
            if reset:self._semantics.extend(sem.copy() for _ in range(self.image_history))
            else:self._semantics.append(sem)
            obs["semantics"]=np.ascontiguousarray(np.concatenate(tuple(self._semantics)),dtype=np.float32)
        if self.mode=="state":
            obj,palm,clear=p.pose()
            rel=np.zeros(3) if obj is None else (obj-palm)/.15
            velocity=np.zeros(3) if obj is None else d.qvel[-6:-3]/.5
            angle=d.qpos[p.joints]/1.5
            obs["privileged"]=np.asarray(np.clip(np.r_[rel,velocity,angle,(clear or 0)/.1],-1,1),dtype=np.float32)
        return obs
    def _info(self,success=False):
        obj,palm,clear=self.plant.pose();n,s,floor=self.plant.contacts()
        rel=None if obj is None else obj-palm
        total=0. if rel is None or self.base_rel is None else float(np.linalg.norm(rel-self.base_rel))
        return {"is_success":bool(success),"time_s":float(self.elapsed),"drive_m":float(self.command),
                "tension_N":float(self.tension),"normal_sum_N":float(n.sum()),"peak_normal_N":float(self.peak_normal),
                "clearance_m":None if clear is None else float(clear),"floor_support_N":float(floor),
                "min_hold_clearance_m":None if not np.isfinite(self.min_hold_clear) else float(self.min_hold_clear),
                "hold_max_shift_m":float(self.hold_max),"hold_floor":bool(self.hold_floor),
                "total_shift_m":total,"max_branch_spread_mm":float(self.max_branch_spread),
                "scenario":asdict(self.scenario)}
    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        if self.renderer is not None:self.renderer.close();self.renderer=None
        p=(options or {}).get("scenario")
        self.scenario=Scenario(**p) if isinstance(p,dict) else p if isinstance(p,Scenario) else sample_scenario(self.np_random) if self.randomize else Scenario()
        # Keep scenario generation independent of camera and force noise draws so
        # different modality ablations using the same segment seed share the same
        # scenario stream whenever episode counts match.
        self._force_rng=np.random.default_rng(int(self.np_random.integers(0,2**32)))
        self._vision_rng=np.random.default_rng(int(self.np_random.integers(0,2**32)))
        self.plant=Plant(self.scenario,self.dt,self.image_size,self.has_vision or self.render_mode=="rgb_array")
        if self.has_vision or self.render_mode=="rgb_array":
            self.renderer=mujoco.Renderer(self.plant.model,height=self.image_size,width=self.image_size)
        self.steps=0;self.command=0.;self.tension=0.;self.prev_action=0.;self._done=False
        self.base_rel=None;self.hold_rel=None;self.hold_max=0.;self.min_hold_clear=np.inf;self.hold_floor=False
        self.peak_normal=0.;self.max_branch_spread=0.;self._forces.clear();self._images.clear();self._semantics.clear();self._latest_rgb=None
        _,_,clear=self.plant.pose();self.prev_clear=0. if clear is None else max(0.,clear)
        obs=self._obs(reset=True)
        return obs,self._info()
    def step(self,action):
        if self._done:raise RuntimeError("Call reset after episode termination.")
        action=np.asarray(action,dtype=np.float32)
        if action.shape!=(1,) or not np.isfinite(action).all():raise ValueError("action must be a finite one-element array")
        a=float(np.clip(action[0],-1,1));p=self.plant
        old=self.command
        # First 250 ms is the V2 settling period. Then action changes the single motor
        # displacement, ramped over physical steps to avoid discontinuous motor commands.
        desired=float(np.clip(old+a*MAX_DELTA*self.control_dt/DEFAULT_CONTROL_DT,0,MAX_DRIVE)) if self.elapsed>=.25-1e-9 else old
        broken=False
        for sub in range(self.substeps):
            t=float(p.data.time)
            self.command=old+(desired-old)*(sub+1)/self.substeps
            self.tension=drive_motor(p.data,self.command,stage_command(t))
            mujoco.mj_step(p.model,p.data)
            if not np.isfinite(p.data.qpos).all() or not np.isfinite(p.data.qvel).all():
                broken=True;break
            obj,palm,clear=p.pose();n,_,floor=p.contacts()
            self.peak_normal=max(self.peak_normal,float(n.sum()))
            q=p.data.qpos[p.joints].reshape(4,2)
            travel=8*q[:,0]+6*q[:,1]
            self.max_branch_spread=max(self.max_branch_spread,float(np.ptp(travel)))
            now=float(p.data.time)
            if obj is not None:
                rel=obj-palm
                if now>=LIFT_START-1e-9 and self.base_rel is None:self.base_rel=rel.copy()
                if now>=HOLD_START-1e-9:
                    if self.hold_rel is None:self.hold_rel=rel.copy()
                    self.hold_max=max(self.hold_max,float(np.linalg.norm(rel-self.hold_rel)))
                    self.min_hold_clear=min(self.min_hold_clear,clear)
                    self.hold_floor|=floor>.02
        self.command=desired;self.steps+=1;self.prev_action=a
        if broken:
            self._done=True
            # Fail loudly without inviting the learner to rely on invalid numerical observations.
            obs={k:np.zeros(space.shape,dtype=space.dtype) for k,space in self.observation_space.spaces.items()}
            return obs,-10.,True,False,{"is_success":False,"numerical_failure":True,"peak_normal_N":float(self.peak_normal),"total_shift_m":0.,"hold_max_shift_m":float(self.hold_max)}
        info=self._info();t=self.elapsed
        clear=0. if info["clearance_m"] is None else max(0.,info["clearance_m"])
        n,_,_=p.contacts()
        # Training reward uses privileged simulator ground truth; actor observations do not.
        # Dense clearance progress, contact before lift, small tracking reward, force and slew penalties.
        r=2.*float(np.clip((clear-self.prev_clear)/LIFT_GOAL,-.15,.15))
        if .25<=t<LIFT_START:r+=.018*np.count_nonzero(n>.05)/4.
        if t>=LIFT_START:
            dz=max(0.,p.data.qpos[p.stage_q])
            r+=.035*np.clip(clear/max(dz,.01),0,1)
            r-=.035*np.clip(info["total_shift_m"]/LIFT_GOAL,0,1)
        r-=.014*min((float(n.sum())/12.)**2,4.)
        r-=.003*(abs(desired-old)/max(MAX_DELTA,1e-8))**2
        self.prev_clear=clear
        terminated=self.steps>=self.max_steps
        success=terminated and (not self.scenario.no_object) and (not self.hold_floor) and self.min_hold_clear>.008 and self.hold_max<.003 and info["total_shift_m"]<.015
        if terminated:r+=6. if success else -3.
        self._done=terminated
        info["is_success"]=bool(success)
        return self._obs(),float(r),terminated,False,info
    def render(self):
        if self.renderer is None:return None
        if self._latest_rgb is None:self._camera_frames()
        # Compact RGB contact sheet, no annotations; training uses individual camera frames.
        imgs=self._latest_rgb
        cols=min(3,len(imgs));rows=(len(imgs)+cols-1)//cols
        blank=np.zeros_like(imgs[0]);filled=imgs+[blank]*(rows*cols-len(imgs))
        return np.concatenate([np.concatenate(filled[i*cols:(i+1)*cols],axis=1) for i in range(rows)],axis=0)
    def close(self):
        if self.renderer is not None:self.renderer.close();self.renderer=None
        self.plant=None
