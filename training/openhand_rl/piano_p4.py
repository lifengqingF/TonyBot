"""P4 moving-palm/wrist and independent splay + flex digit mechanics.

Real MuJoCo joint actuators for palm xyz + yaw and each digit MCP abduction
and 3 sagittal hinges. Key contact only through collision. The learned P1
depth controller transfers to the selected finger; palm waypoint planning
is analytic, not yet learned. Geometry is simplified, not a human thumb.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
from xml.etree import ElementTree as ET
import math
import numpy as np
import mujoco
import torch
from .piano import Piano, PianoKeyParams, piano_geometry,_dip_angle
from .piano_p1 import (FINGER_LENGTHS,PAD_RADIUS,PHYSICS_DT,CONTROL_DT,
                       JOINTS,LIMITS,TORQUES,KP,KV,ik)
from .piano_p1_train import model
from .piano_acceptance import Cue,match_events,CONTACT_CAP_N
from .common import json_write,sha256,provenance

FINGERS=tuple(range(5))
OFFSETS=np.array([-.047,-.0235,0,.0235,.047])
ORIGIN=np.array([0.,-.04,.14,0.])
PARK=np.array([0.,-.50,.10,.10])  # splay/MCP/PIP/DIP
PALM_NAMES=("x","y","z","yaw")
PALM_RANGES=((-0.48,.48),(-.11,.18),(-.075,.035),(-.60,.60))
SPLAY_LIMIT=.52
KEY_MIN,KEY_MAX=48,79
# Separate anthropomorphic-inspired thumb variant. Left thumb CMC is
# proximal/offset; its metacarpal and TWO phalanges are different links.
THUMB_ROOT=np.array([-.045,-.014,-.004])
THUMB_LENGTHS=(.036,.025,.020)
THUMB_FLEX_JOINTS=("cmc_flex","mcp","ip")
THUMB_JOINTS=("cmc_opposition","cmc_flex","cmc_roll","mcp","ip")
THUMB_FLEX_LIMITS=((-0.75,1.25),(0.,1.80),(0.,1.35))
THUMB_OPPOSITION_LIMIT=.95
THUMB_ROLL_LIMIT=.60
THUMB_PARK=np.array([0.,-.48,0.,.10,.10])
THUMB_IP_TARGET=.20

def thumb_ik(distance,z,root_z):
    a,b,c=THUMB_LENGTHS
    length=math.sqrt(b*b+c*c+2*b*c*math.cos(THUMB_IP_TARGET))
    offset=math.atan2(c*math.sin(THUMB_IP_TARGET),b+c*math.cos(THUMB_IP_TARGET))
    dy,dz=distance,root_z-z
    co=(dy*dy+dz*dz-a*a-length*length)/(2*a*length)
    if not -1.<=co<=1.:raise ValueError("thumb unreachable")
    flex=math.acos(co)
    shoulder=math.atan2(dz,dy)-math.atan2(length*math.sin(flex),a+length*math.cos(flex))
    q=np.array([shoulder,flex-offset,THUMB_IP_TARGET])
    if any(not lo<=v<=hi for v,(lo,hi) in zip(q,THUMB_FLEX_LIMITS)):raise ValueError(f"thumb limits {q}")
    return q
LIFT_Z=.135
DEV_SEED=20270117
TEST_SEED=20270116

def rot(yaw):
    c,s=math.cos(yaw),math.sin(yaw);return np.array([[c,-s],[s,c]])

def augment_mobile(xml,keys,digits=FINGERS,opposed_thumb=False):
    root=ET.fromstring(xml);world=root.find("worldbody")
    palm=ET.SubElement(world,"body",name="moving_palm",pos="0 -.04 .14",gravcomp="1")
    for name,axis,rg in zip(PALM_NAMES,("1 0 0","0 1 0","0 0 1","0 0 1"),PALM_RANGES):
        ET.SubElement(palm,"joint",name=f"palm_{name}",type="hinge" if name=="yaw" else "slide",
            axis=axis,range=" ".join(map(str,rg)),damping=".08" if name=="yaw" else "2.",
            armature=".0005" if name=="yaw" else ".015")
    ET.SubElement(palm,"geom",name="palm_shell",type="box",pos="0 -.018 0",size=".060 .018 .008",
        mass=".14",rgba=".55 .63 .74 1",contype="2",conaffinity="1")
    act=ET.SubElement(root,"actuator")
    for name,rg in zip(PALM_NAMES,PALM_RANGES):
        yaw=name=="yaw"
        ET.SubElement(act,"position",name=f"palm_{name}_servo",joint=f"palm_{name}",
          kp="8" if yaw else "2400",kv=".4" if yaw else "45",
          ctrlrange=" ".join(map(str,rg)),forcerange="-2 2" if yaw else "-24 24")
    bits=[4<<i for i in digits]
    for digit,bit in zip(digits,bits):
        prefix=f"finger_{digit}";parent=palm
        thumb=opposed_thumb and digit==0
        lengths=THUMB_LENGTHS if thumb else FINGER_LENGTHS
        flex_names=THUMB_FLEX_JOINTS if thumb else JOINTS
        flex_limits=THUMB_FLEX_LIMITS if thumb else LIMITS
        root_pos=THUMB_ROOT if thumb else np.array([OFFSETS[digit],0.,0.])
        typ=2|bit;aff=1|sum(b for b in bits if b!=bit)
        for i,(j,length,limits) in enumerate(zip(flex_names,lengths,flex_limits)):
            pos=" ".join(map(str,root_pos)) if i==0 else f"0 {lengths[i-1]} 0"
            b=ET.SubElement(parent,"body",name=f"{prefix}_{j}",pos=pos,gravcomp="1")
            if i==0:
                side="cmc_opposition" if thumb else "splay"
                side_limit=THUMB_OPPOSITION_LIMIT if thumb else SPLAY_LIMIT
                ET.SubElement(b,"joint",name=f"{prefix}_{side}_hinge",type="hinge",axis="0 0 1",
                    range=f"{-side_limit} {side_limit}",damping=".001",armature=".00003")
            ET.SubElement(b,"joint",name=f"{prefix}_{j}_hinge",type="hinge",axis="-1 0 0",
                range=" ".join(map(str,limits)),damping=".0008",armature=".000025")
            if i==0 and thumb:
                # Axial CMC roll pronates the metacarpal and its asymmetric
                # pad/phalanges, in addition to yaw and flex.
                ET.SubElement(b,"joint",name=f"{prefix}_cmc_roll_hinge",type="hinge",axis="0 1 0",
                    range=f"{-THUMB_ROLL_LIMIT} {THUMB_ROLL_LIMIT}",damping=".001",armature=".00003")
            start=.004 if i==0 else .002;end=length-(.006 if i==2 else .003)
            ET.SubElement(b,"geom",name=f"{prefix}_{j}_link",type="capsule",
                fromto=f"0 {start} 0 0 {end} 0",size=str(([.0065,.0055,.0045] if thumb else [.006,.005,.0035])[i]),
                mass=str(([.016,.010,.007] if thumb else [.012,.008,.005])[i]),rgba=".78 .59 .45 1" if thumb else ".66 .71 .78 1",contype=str(typ),
                conaffinity=str(aff),solref=".004 1",friction=".65 .01 .001")
            parent=b
        ET.SubElement(parent,"geom",name=f"{prefix}_pad",type="ellipsoid" if thumb else "sphere",
            pos=f"0 {lengths[-1]} 0",size=".005 .0045 .004" if thumb else str(PAD_RADIUS),mass=".003",
            rgba=".75 .62 .43 1",contype=str(typ),conaffinity=str(aff),solref=".004 1",friction=".65 .01 .001")
        ET.SubElement(parent,"site",name=f"{prefix}_tip",pos=f"0 {lengths[-1]} 0",size=".001")
        side="cmc_opposition" if thumb else "splay"
        sl=THUMB_OPPOSITION_LIMIT if thumb else SPLAY_LIMIT
        ET.SubElement(act,"position",name=f"{prefix}_{side}_servo",joint=f"{prefix}_{side}_hinge",
            kp="2.5",kv=".024",ctrlrange=f"{-sl} {sl}",forcerange="-.085 .085")
        if thumb:
            ET.SubElement(act,"position",name=f"{prefix}_cmc_roll_servo",joint=f"{prefix}_cmc_roll_hinge",
                kp="1.5",kv=".018",ctrlrange=f"{-THUMB_ROLL_LIMIT} {THUMB_ROLL_LIMIT}",forcerange="-.065 .065")
        for j,g,v,t,l in zip(flex_names,KP,KV,TORQUES,flex_limits):
            ET.SubElement(act,"position",name=f"{prefix}_{j}_servo",joint=f"{prefix}_{j}_hinge",
                kp=str(g),kv=str(v),ctrlrange=" ".join(map(str,l)),forcerange=f"{-t} {t}")
    return ET.tostring(root,encoding="unicode")

class MovingPiano(Piano):
    def __init__(self,params=PianoKeyParams(),digits=FINGERS,per_key_params=None,opposed_thumb=False,augment_fn=None):
        self.digits=tuple(digits);self.opposed_thumb=opposed_thumb
        super().__init__(first=KEY_MIN,last=KEY_MAX,params=params,dt=PHYSICS_DT,
            augment_xml=augment_fn or (lambda xml,keys:augment_mobile(xml,keys,self.digits,self.opposed_thumb)),per_key_params=per_key_params)
        self.palm_body=int(self.model.body("moving_palm").id)
        js=[int(self.model.joint(f"palm_{n}").id) for n in PALM_NAMES]
        self.pq=self.model.jnt_qposadr[js];self.pv=self.model.jnt_dofadr[js]
        self.pa=[int(self.model.actuator(f"palm_{n}_servo").id) for n in PALM_NAMES]
        self.fq={};self.fv={};self.fa={};self.flex_q={};self.flex_v={};self.tip={};self.pad={};self.owner={};self.roots={};self.links={}
        for d in self.digits:
            prefix=f"finger_{d}";thumb=self.is_thumb(d)
            names=THUMB_JOINTS if thumb else ("splay",*JOINTS)
            flex=THUMB_FLEX_JOINTS if thumb else JOINTS
            js=[int(self.model.joint(f"{prefix}_{j}_hinge").id) for j in names]
            self.fq[d]=self.model.jnt_qposadr[js];self.fv[d]=self.model.jnt_dofadr[js]
            ix=[names.index(j) for j in flex]
            self.flex_q[d]=self.fq[d][ix];self.flex_v[d]=self.fv[d][ix]
            self.fa[d]=[int(self.model.actuator(f"{prefix}_{j}_servo").id) for j in names]
            self.tip[d]=int(self.model.site(f"{prefix}_tip").id)
            self.pad[d]=int(self.model.geom(f"{prefix}_pad").id)
            self.links[d]=[int(self.model.body(f"{prefix}_{j}").id) for j in flex]
            self.roots[d]=self.links[d][0]
            for name in [f"{prefix}_{j}_link" for j in flex]+[f"{prefix}_pad"]:
                self.owner[int(self.model.geom(name).id)]=d
        self.reset_hand()
    def is_thumb(self,d):
        return self.opposed_thumb and d==0
    def park_pose(self,d):
        return (THUMB_PARK if self.is_thumb(d) else PARK).copy()
    def root_offset(self,d):
        return THUMB_ROOT.copy() if self.is_thumb(d) else np.array([OFFSETS[d],0.,0.])
    def reset_hand(self):
        self.reset(settle_s=0.)
        self.data.qpos[self.pq]=0;self.data.ctrl[self.pa]=0
        for d in self.digits:
            self.data.qpos[self.fq[d]]=self.park_pose(d);self.data.ctrl[self.fa[d]]=self.park_pose(d)
        mujoco.mj_forward(self.model,self.data)
        for _ in range(150):self.step()
        self.data.time=0.;self.events.clear()
    def palm_pose(self):
        return np.r_[self.data.xpos[self.palm_body],self.data.qpos[self.pq[-1]]]
    def set_palm(self,pose):
        command=np.asarray(pose)-ORIGIN
        if any(not lo<=v<=hi for v,(lo,hi) in zip(command,PALM_RANGES)):
            raise ValueError(f"palm target outside actuator range {pose}")
        self.data.ctrl[self.pa]=command
    def set_digit(self,d,q):
        self.data.ctrl[self.fa[d]]=q
    def target(self,n,mixed=False):
        k=self.geometry[n]
        y=(.045 if k.white else .069) if mixed and self.opposed_thumb else (.044 if mixed and k.white else k.reference_y_m+.005)
        return np.array([k.x_m,y,k.top_z_m+PAD_RADIUS])
    def contact_depth(self,n,y):
        k=self.geometry[n];q=_dip_angle(k,.0092)
        return (k.pivot_y_m-y)*math.sin(q)+k.point_z_m*(1-math.cos(q))
    def plan(self,d,n,yaw,reach=.060):
        """Align selected digit's root with reachable sagittal target at nonzero yaw."""
        key=self.target(n)
        if self.is_thumb(d) and reach==.060:reach=.052
        offset=self.root_offset(d)
        root_xy=key[:2]-[0,reach]
        palm_xy=root_xy-rot(yaw)@offset[:2]
        pose=np.r_[palm_xy,key[2]-PAD_RADIUS+.04-offset[2],yaw]
        return pose
    def inverse(self,d,target,pose=None):
        # Actual measured palm transform in feedback. A future planned
        # pose can be used to preposition while the hand is safely lifted.
        if pose is None:
            root=self.data.xpos[self.roots[d]];yaw=self.palm_pose()[3]
        else:
            yaw=pose[3];offset=self.root_offset(d);root=np.r_[pose[:2]+rot(yaw)@offset[:2],pose[2]+offset[2]]
        local=rot(-yaw)@(np.asarray(target[:2])-root[:2])
        angle=math.atan2(-local[0],local[1]);distance=float(np.linalg.norm(local))
        if self.is_thumb(d):
            if abs(angle)>THUMB_OPPOSITION_LIMIT:raise ValueError(f"thumb opposition unreachable {angle}")
            q=thumb_ik(distance,float(target[2]),float(root[2]))
            # Roll is physically actuated/tested in T0/T2; piano strategy
            # initially parks axial roll at zero for sagittal reach.
            return np.r_[angle,q[0],0.,q[1:]]
        if abs(angle)>SPLAY_LIMIT:raise ValueError(f"splay unreachable {angle}")
        q=ik(distance,float(target[2]),base_y=0.,base_z=float(root[2]))
        return np.r_[angle,q]
    def contacts(self,assign):
        wrong=nonpad=inter=0;inter_peak=0.
        f=np.zeros(6)
        for i,c in enumerate(self.data.contact):
            a,b=int(c.geom1),int(c.geom2);p,q=self.owner.get(a),self.owner.get(b)
            key=self.key_geoms.get(a,self.key_geoms.get(b))
            mujoco.mj_contactForce(self.model,self.data,i,f)
            if f[0]<=1e-5:continue
            if p is not None and q is not None and p!=q:
                inter+=1;inter_peak=max(inter_peak,float(f[0]))
            if key is not None:
                d=p if p is not None else q
                if d not in assign or assign[d]!=key:wrong+=1
                if d is None or self.pad[d] not in (a,b):nonpad+=1
        return wrong,nonpad,inter,inter_peak

def feasible_group_pose(p,group,mixed,reach_options=None):
    """Reachability and static collision check on independent planning data.

    Does not move/modify the live hand or keys. The actual transition and
    physical contact still must pass the unchanged trajectory gate.
    """
    d0,n0,yaw,_=sorted(group,key=lambda t:t[0])[len(group)//2]
    options=(.060,.055,.052,.048) if len(group)==1 else (.045,.040,.037,.033,.050,.055) if any(p.is_thumb(d) for d,_,_,_ in group) else (.055,.050,.045,.040,.060)
    if reach_options is not None:options=tuple(reach_options)
    target={d:p.target(n,mixed) for d,n,_,_ in group}
    for reach,offset in [(r,np.array([0.,0.,0.,0.])) for r in options]+(
        [(r,np.array([dx,dy,dz,0.])) for r in options for dx,dy,dz in
         ((0.,-.004,0.),(0.,.004,0.),(-.003,0.,0.),(.003,0.,0.),(0.,0.,-.004),(0.,0.,.004),
          (0.,-.004,-.003),(0.,.004,-.003),(0.,-.006,.002))] if mixed or any(p.is_thumb(d) for d,_,_,_ in group) else []):
        if mixed:
            roots=[target[d][:2]-[0,reach]-rot(yaw)@p.root_offset(d)[:2] for d,n,_,_ in group]
            goal=np.r_[np.mean(roots,axis=0),np.mean([p.geometry[n].top_z_m+.04-p.root_offset(d)[2] for d,n,_,_ in group]),yaw]
        else:goal=p.plan(d0,n0,yaw,reach=reach)
        goal+=offset
        if any(not lo<=v<=hi for v,(lo,hi) in zip(goal-ORIGIN,PALM_RANGES)):continue
        qmap={d:p.park_pose(d) for d in p.digits}
        for q in qmap.values():q[0]=-yaw
        feasible=True
        for d,n,_,_ in group:
            rest=target[d]+[0,0,.004]
            bottom=target[d].copy();bottom[2]-=p.contact_depth(n,rest[1])
            # Leave headroom for physical palm deflection under simultaneous load.
            bottom2=bottom.copy();loaded=goal.copy();loaded[2]+=.0017 if len(group)>2 else .0008
            try:
                qmap[d]=p.inverse(d,rest,goal);p.inverse(d,bottom,goal);p.inverse(d,bottom2,loaded)
                if p.is_thumb(d):
                    # Screen the actual deepest commanded tip, not just nominal dip.
                    # Preserve flex headroom under measured palm deflection.
                    low=target[d].copy();low[2]-=p.contact_depth(n,rest[1])*(1.065 if mixed else 1.)
                    dz=.0022 if len(group)>2 else .0012
                    for dx,dy in ((0.,0.),(.0005,0.),(-.0005,0.),(0.,.0005),(0.,-.0005)):
                        q=p.inverse(d,low,goal+np.array([dx,dy,dz,0.]))
                        if q[3]<.075:raise ValueError("thumb flex headroom below planned margin")
            except ValueError:
                feasible=False;break
        if not feasible:continue
        probe=mujoco.MjData(p.model);probe.qpos[p.pq]=goal-ORIGIN
        if hasattr(p,"roll_q"):probe.qpos[p.roll_q]=p.roll_target
        for d,q in qmap.items():probe.qpos[p.fq[d]]=q
        mujoco.mj_forward(p.model,probe)
        unsafe=False
        for c in probe.contact:
            a,b=int(c.geom1),int(c.geom2);da,db=p.owner.get(a),p.owner.get(b)
            if c.dist>=-1e-5:continue
            if da is not None and db is not None and da!=db:unsafe=True
            if (a in p.key_geoms and db is not None) or (b in p.key_geoms and da is not None):unsafe=True
        if not unsafe:return goal,float(reach)
    raise ValueError("no reachable collision-free palm plan at requested wrist yaw")

def lerp(a,b,u):
    t=float(np.clip(u,0.,1.));t=t*t*(3.-2.*t)
    return np.asarray(a)+(np.asarray(b)-np.asarray(a))*t

def run_targets(targets,net,params=PianoKeyParams(),digits=FINGERS,trace=False):
    return run_groups([[t] for t in targets],net,params,digits,trace)

def run_groups(groups,net,params=PianoKeyParams(),digits=FINGERS,trace=False,per_key_params=None,trace_every=10,opposed_thumb=False,thumb_net=None,record_thumb=False,adaptive_motion=False,adaptive_geometry=False,short_net=None,camera_monitor=None,timed_phrases=None,global_starts=None,fast_transition=False,overlap_transition=False,direct_transition=False,repeat_lead=None,piano_factory=MovingPiano):
    """Execute actual move/press groups, with independently learned finger actions.

    Sequential single targets, or selected simultaneous groups, all require a
    common physical palm pose and nonzero actual yaw during each contact.
    """
    p=piano_factory(params,digits,per_key_params,opposed_thumb);rows=[];cues=[];reports=[];thumb_examples=[]
    peak=total_peak=0.;wrong=nonpad=inter=breach=0;inter_peak=0.
    max_pos_error=0.;max_yaw_error=0.;motion=[];failed=None
    phase="setup";assign={};beat_targets=[];phrase_windows=[];phase_times=[];deadlines=[]
    def step():
        nonlocal peak,total_peak,wrong,nonpad,inter,breach,inter_peak
        ev=p.step();f=max(p._contact.values());peak=max(peak,f);total_peak=max(total_peak,sum(p._contact.values()))
        breach+=int(f>CONTACT_CAP_N);w,b,c,k=p.contacts(assign);wrong+=w;nonpad+=b;inter+=c;inter_peak=max(inter_peak,k)
        if camera_monitor is not None:camera_monitor.observe(p.model,p.data,phase)
        if trace and (round(p.data.time/p.dt)%trace_every==0 or ev):
            rows.append({"t":p.data.time,"phase":phase,"palm":p.palm_pose().tolist(),
                "fingers":[{"id":d,"q":p.data.qpos[p.fq[d]].tolist(),"ctrl":p.data.ctrl[p.fa[d]].tolist(),
                  "links":[p.data.xpos[j].tolist() for j in p.links[d]]+
                    [p.data.site_xpos[p.tip[d]].tolist()]} for d in digits],
                "contacts":[{"key":n,"force_N":p._contact[n],"depth_mm":p.depth_m(n)*1000} for n in p.notes if p._contact[n]>.001 or p.depth_m(n)>.001],
                "events":ev})
    def move_palm(dst,period,digit_dst=None):
        nonlocal phase
        src=p.palm_pose();phase_start=p.data.time
        if adaptive_motion:
            delta=np.asarray(dst)-src
            # Translation and yaw speeds bounded; distance-aware duration.
            if phase=="shift":period=float(np.clip(max(np.linalg.norm(delta[:2])/.85,abs(delta[3])/2.2)+.12,.15,.55))
            elif phase in ("lift","lower"):period=float(np.clip(abs(delta[2])/.36+.07,.12,.29))
        digit_src={d:p.data.qpos[p.fq[d]].copy() for d in digit_dst} if digit_dst else {}
        if digit_dst:period=max(period,.13)
        motion.append({"from":src.tolist(),"to":np.asarray(dst).tolist(),"planned_duration_s":period})
        for i in range(round(period/p.dt)):
            if i%round(CONTROL_DT/p.dt)==0:
                p.set_palm(lerp(src,dst,(i+1)*p.dt/period))
                if digit_dst:
                    for d,q in digit_dst.items():p.set_digit(d,lerp(digit_src[d],q,(i+1)*p.dt/period))
            step()
        p.set_palm(dst)
        if digit_dst:
            for d,q in digit_dst.items():p.set_digit(d,q)
        stable=0
        for _ in range(160):
            step()
            if adaptive_motion:
                err=p.palm_pose()-dst;v=p.data.qvel[p.pv]
                good=np.linalg.norm(err[:3])<.00035 and abs(err[3])<.006 and np.linalg.norm(v[:3])<.009 and abs(v[3])<.04
                if digit_dst:
                    good=good and all(np.max(abs(p.data.qpos[p.fq[d]]-q))<.010 and np.max(abs(p.data.qvel[p.fv[d]]))<.12 for d,q in digit_dst.items())
                stable=stable+1 if good else 0
                if stable>=10:break
        phase_times.append(dict(phase=phase,planned=period,actual=p.data.time-phase_start))
    def move_digits(dst,period):
        src={d:p.data.qpos[p.fq[d]].copy() for d in dst};phase_start=p.data.time
        for i in range(round(period/p.dt)):
            if i%round(CONTROL_DT/p.dt)==0:
                for d,t in dst.items():p.set_digit(d,lerp(src[d],t,(i+1)*p.dt/period))
            step()
        for d,t in dst.items():p.set_digit(d,t)
        stable=0
        for _ in range(80):
            step()
            if adaptive_motion:
                good=all(np.max(abs(p.data.qpos[p.fq[d]]-t))<.010 and np.max(abs(p.data.qvel[p.fv[d]]))<.12 for d,t in dst.items())
                stable=stable+1 if good else 0
                if stable>=8:break
        phase_times.append(dict(phase=phase,planned=period,actual=p.data.time-phase_start))
    try:
        for group_index,group in enumerate(groups):
            group_started=p.data.time
            d0,n0,yaw,_=sorted(group,key=lambda t:t[0])[len(group)//2]
            if any(t[2]!=yaw for t in group):raise ValueError("group yaw must be common")
            if len({t[0] for t in group})!=len(group) or len({t[1] for t in group})!=len(group):
                raise ValueError("duplicate finger/key in group")
            mixed=len({p.geometry[t[1]].white for t in group})>1
            if adaptive_geometry:
                goal,planned_reach=feasible_group_pose(p,group,mixed)
            elif mixed:
                planned_reach=.055
                roots=[p.target(n,True)[:2]-[0,.055]-rot(yaw)@p.root_offset(d)[:2]
                        for d,n,_,_ in group]
                goal=np.r_[np.mean(roots,axis=0),np.mean([p.geometry[n].top_z_m+.04-p.root_offset(d)[2] for d,n,_,_ in group]),yaw]
            else:
                planned_reach=(.045 if opposed_thumb and any(d==0 for d,_,_,_ in group) else .055) if len(group)>1 else .060
                goal=p.plan(d0,n0,yaw,reach=planned_reach)
            # Lift BEFORE changing digit posture. Preposition at clearance,
            # then lower with the intended rest geometry. No near-key sweep.
            phase="lift";loc=p.palm_pose();assign={}
            lift_z=LIFT_Z-(.020 if direct_transition else .010 if fast_transition else 0.)
            move_palm(np.r_[loc[:2],lift_z,loc[3]],.22)
            phase="park"
            parked={i:p.park_pose(i) for i in digits}
            for q in parked.values():q[0]=-loc[3]
            if not direct_transition:move_digits(parked,.10 if fast_transition else .14)
            if not overlap_transition:
                phase="shift";move_palm(np.r_[goal[:2],lift_z,goal[3]],.43)
            target={d:p.target(n,mixed) for d,n,yaw,speed in group}
            rest={d:v+np.array([0.,0.,.004]) for d,v in target.items()}
            zrest={d:v[2] for d,v in rest.items()};ztarget={d:target[d][2]-p.contact_depth(n,target[d][1])*(1.065 if short_net is not None and ((planned_reach<=.049 and not p.is_thumb(d)) or (mixed and p.is_thumb(d))) else 1.) for d,n,_,_ in group};pos=zrest.copy()
            pre={i:p.park_pose(i) for i in digits}
            for q in pre.values():q[0]=-yaw
            for d,r in rest.items():pre[d]=p.inverse(d,r,goal)
            if overlap_transition:
                # Both trajectories begin at clearance, after all held keys rearm.
                phase="shift";move_palm(np.r_[goal[:2],lift_z,goal[3]],.43,digit_dst=pre)
            else:
                phase="prealign";move_digits(pre,.13 if fast_transition else .20)
            phase="lower";move_palm(goal,.26)
            err=p.palm_pose()-goal;poserr=float(np.linalg.norm(err[:3])*1000)
            yawerr=abs(float(err[3])*180/math.pi);max_pos_error=max(max_pos_error,poserr);max_yaw_error=max(max_yaw_error,yawerr)
            phase="align";move_digits({d:p.inverse(d,r) for d,r in rest.items()},.04 if fast_transition else .05)
            ready_error={d:float(np.linalg.norm(p.data.site_xpos[p.tip[d]]-r)*1000) for d,r in rest.items()}
            # Vary command onset relative to a continuous 5 ms controller clock.
            # Target cue is after spatial preparation, not a reaction-time claim.
            phase="align";phase_shift=(sum(d+n for d,n,_,_ in group)+group_index)%5
            for _ in range(phase_shift):step()
            phase="press";assign={d:n for d,n,_,_ in group};start=p.data.time
            # Fixed known-cue preview for black vs white lever travel.
            preview=.010 if adaptive_geometry and mixed else 0.
            on=start+preview;off=on+.40
            commands={d:[] for d in assign}
            if timed_phrases is None:
                for d,n in assign.items():
                    commands[d].append((on-(preview if not p.geometry[n].white else 0.),off))
                    cues.append(Cue(n,on,off))
            else:
                # Rhythm targets are frozen before pressing; preview only uses
                # known future cues, never actual future key events.
                rhythm_start=start+.160 if global_starts is None else float(global_starts[group_index])
                for offset,hold,selected in timed_phrases[group_index]:
                    beat_on=rhythm_start+offset;beat_off=beat_on+hold
                    cmd_off=beat_off-.055
                    for d in selected:
                        n=assign[d]
                        repeat=bool(commands[d]) and repeat_lead is not None
                        cmd_on=beat_on-(repeat_lead if repeat else .105)
                        commands[d].append((cmd_on-(preview if not p.geometry[n].white else 0.),cmd_off))
                        cues.append(Cue(n,cmd_on,cmd_off))
                        beat_targets.append(dict(midi=n,on=beat_on,off=beat_off,phrase=group_index,
                            command_on=cmd_on,command_off=cmd_off))
                off=max(b for seq in commands.values() for _,b in seq)
                earliest=min(a for seq in commands.values() for a,_ in seq)
                if global_starts is not None:
                    deadlines.append(dict(index=group_index,ready_s=start,command_deadline_s=earliest,
                        slack_s=earliest-start,planned_first_on=rhythm_start))
                    if start>earliest+p.dt:raise ValueError("missed immutable onset preparation deadline")
                on=rhythm_start
                phrase_windows.append(dict(index=group_index,start=on,end=off+.055,
                    prepare_s=on-group_started,planned_pose=goal.tolist()))
            on_poses={d:None for d,n,_,_ in group};on_q={};on_spans={};max_digit_force={d:0. for d,n,_,_ in group};end=off+.28
            release_stable=0;repeat_latched=set()
            for i in range(round((end-start)/p.dt)):
                active_by={}
                for d,n in assign.items():
                    active_by[d]=False
                    for j,(a,b) in enumerate(commands[d]):
                        if not a<=p.data.time<b:continue
                        if repeat_lead is not None and j>0:
                            # A repeated command may not start until the key
                            # has actually returned past its release threshold.
                            if (d,j) not in repeat_latched and not p._pressed[n]:
                                repeat_latched.add((d,j))
                            if (d,j) not in repeat_latched:continue
                        active_by[d]=True
                phase="press" if p.data.time<off else "release"
                if round(p.data.time/p.dt)%round(CONTROL_DT/p.dt)==0:
                    obs=[]
                    for d,n,_,speed in group:
                        obs.append([float(active_by[d]),speed/.2,(pos[d]-ztarget[d])/.014,(zrest[d]-pos[d])/.014,
                          (p.data.site_xpos[p.tip[d]][2]-zrest[d])/.014,
                          *p.data.qpos[p.flex_q[d]],*(p.data.qvel[p.flex_v[d]]/10),
                          p.depth_m(n)/.01,p.velocity_m_s(n)/.25,p._contact[n]/4])
                    with torch.no_grad():
                        obs_t=torch.tensor(obs,dtype=torch.float32)
                        actions=(short_net if short_net is not None and planned_reach<=.049 else net)(obs_t).flatten().numpy()
                        if thumb_net is not None:
                            for ai,(d,_,_,_) in enumerate(group):
                                if p.is_thumb(d):actions[ai]=float(thumb_net(obs_t[ai]).item())
                    for ai,((d,n,_,speed),action) in enumerate(zip(group,actions)):
                        prev_pos=pos[d]
                        lim=speed*CONTROL_DT*1000 if active_by[d] else .8
                        delta=float(np.clip(action,-lim,.8))*.001
                        if active_by[d] and p._contact[n]>3.:delta=max(delta,.0003)
                        pos[d]=float(np.clip(pos[d]+delta,ztarget[d],zrest[d]))
                        if record_thumb and p.is_thumb(d):thumb_examples.append((obs[ai],(pos[d]-prev_pos)*1000))
                        point=target[d].copy();point[2]=pos[d];p.set_digit(d,p.inverse(d,point))
                old=len(p.events);step()
                for d,n,_,_ in group:
                    max_digit_force[d]=max(max_digit_force[d],p._contact[n])
                    if any(e["type"]=="key_on" and e["midi"]==n for e in p.events[old:]):
                        on_poses[d]=p.palm_pose().tolist()
                        on_q[d]=p.data.qpos[p.fq[d]].tolist()
                        xs=[float((rot(-p.palm_pose()[3])@(p.data.site_xpos[p.tip[k]][:2]-p.palm_pose()[:2]))[0]) for k in digits]
                        on_spans[d]=1000*(max(xs)-min(xs))
                if fast_transition and p.data.time>=off+.055:
                    safe=all(not p._pressed[n] and p.depth_m(n)<.001 and
                        abs(pos[d]-zrest[d])<.0001 and p._contact[n]<.01 and
                        abs(p.data.site_xpos[p.tip[d]][2]-zrest[d])<.001 for d,n,_,_ in group)
                    release_stable=release_stable+1 if safe else 0
                    if release_stable>=10:break
            for d,n,_,_ in group:
                on_pose=on_poses[d];on_yaw=float(on_pose[3]*180/math.pi) if on_pose else None
                on_error=np.array(on_pose)-goal if on_pose else None
                reports.append({"digit":d,"midi":n,"black":not p.geometry[n].white,"planned_pose":goal.tolist(),
                    "pose_error_mm":poserr,"yaw_error_deg":yawerr,"ready_tip_error_mm":ready_error[d],"planned_horizontal_reach_m":planned_reach,
                    "cue_s":on,"motion_prepare_s":on-group_started,"preview_s":preview if not p.geometry[n].white else 0.,
                    "actual_on_pose":on_pose,"actual_on_yaw_deg":on_yaw,
                    "actual_on_digit_q":on_q.get(d),"actual_on_tip_span_mm":on_spans.get(d),
                    "loaded_pose_error_mm":float(np.linalg.norm(on_error[:3])*1000) if on_pose else None,
                    "loaded_yaw_error_deg":float(abs(on_error[3])*180/math.pi) if on_pose else None,
                    "peak_contact_N":max_digit_force[d],"rearmed_after":bool(not p._pressed[n] and p.depth_m(n)<.001)})
                if p._pressed[n] or p.depth_m(n)>=.001:raise ValueError("key not rearmed before travel")
    except ValueError as e:failed=str(e)
    score=match_events(cues,p.events)
    rearmed=all(not p._pressed[n] and p.depth_m(n)<.001 for n in p.notes)
    # Actual yaw at each contact, and palm pose precision, not commanded values.
    pose_ok=all(r["actual_on_pose"] is not None and r["pose_error_mm"]<=1.5 and
                r["yaw_error_deg"]<=1. and r["ready_tip_error_mm"]<=1.5 and
                r["loaded_pose_error_mm"]<=2.5 and r["loaded_yaw_error_deg"]<=1.5 and
                abs(r["actual_on_yaw_deg"])>=8. for r in reports)
    grouped={}
    for event in score["matches"]:
        if event["type"]=="key_on":grouped.setdefault(round(event["cue_s"],8),[]).append(event["actual_s"])
    # Events occur on integer physics ticks; subtract ticks before converting
    # to milliseconds, avoiding a false 20.0000000001 ms gate rejection.
    max_skew=max((round(max(x)/p.dt)-round(min(x)/p.dt) for x in grouped.values() if len(x)>1),default=0)*p.dt*1000
    success=bool(max_skew<=20. and failed is None and len(reports)==sum(map(len,groups)) and pose_ok and
        not(score["missing"] or score["extras"] or wrong or nonpad or inter or breach) and rearmed)
    return {"success":success,"failure":failed,"score":score,"events":p.events,"targets":reports,
        "requested_groups":[[list(t) for t in g] for g in groups],"peak_N":peak,"peak_total_N":total_peak,
        "wrong_contacts":wrong,"nonpad_contacts":nonpad,"inter_finger_contacts":inter,
        "inter_finger_peak_N":inter_peak,"force_breach_samples":breach,"rearmed":bool(rearmed),
        "max_pose_error_mm":max_pos_error,"max_yaw_error_deg":max_yaw_error,
        "plant_roll":p.roll_report() if hasattr(p,"roll_report") else None,"motion":motion,"phase_times":phase_times,"deadlines":deadlines,"beat_targets":beat_targets,"phrase_windows":phrase_windows,"max_group_sync_ms":float(max_skew),"sim_duration_s":float(p.data.time),"trace":rows,"thumb_examples":thumb_examples}

MODES=("cross_single","white_five","black_pair","mixed_pair")

def fixtures(seed,per_mode):
    rng=np.random.default_rng(seed);keys=piano_geometry(KEY_MIN,KEY_MAX)
    whites=[k.midi for k in keys if k.white];blacks=[k.midi for k in keys if not k.white]
    # Avoid keyboard edges; choose groups that require measurable palm movement.
    white_groups=[tuple(whites[i:i+5]) for i in range(1,len(whites)-5)]
    # Black keys not consecutive chromatic keys; select equal adjacent white-pitch spacing.
    bgeo=[k for k in keys if not k.white]
    black_pairs=[(a.midi,b.midi) for a,b in zip(bgeo,bgeo[1:]) if abs(b.x_m-a.x_m-.0235)<1e-6]
    mixed_pairs=[(a.midi,b.midi) for a,b in zip(keys,keys[1:]) if a.white!=b.white]
    rows=[]
    for mode in MODES:
        for i in range(per_mode):
            params=PianoKeyParams(downweight_g=float(rng.uniform(47.5,52.5)),upweight_g=float(rng.uniform(23.75,26.25)))
            sign=float(rng.choice([-1,1]));groups=[]
            if mode=="cross_single":
                # Three selected digits, white/black/white; wide lateral shift.
                for j,color in enumerate((whites,blacks,whites)):
                    n=int(rng.choice(color));d=int((i+j*2)%5)
                    yaw=float(sign*((-1)**j)*rng.uniform(.16,.32))
                    groups.append([(d,n,yaw,float(rng.uniform(.105,.14)))])
            else:
                choices=white_groups if mode=="white_five" else black_pairs if mode=="black_pair" else mixed_pairs
                i1,i2=rng.choice(len(choices),size=2,replace=False)
                for j,idx in enumerate([i1,i2]):
                    notes=choices[int(idx)];yaw=float(sign*((-1)**j)*rng.uniform(.16,.25 if mode!="mixed_pair" else .19))
                    digits=FINGERS if mode=="white_five" else (1,2) if i%2==0 else (2,3)
                    speed=float(rng.uniform(.105,.125))
                    groups.append([(d,n,yaw,speed) for d,n in zip(digits,notes)])
            rows.append((mode,i,groups,params))
    return rows

NET=None
def init_worker(path):
    global NET
    torch.set_num_threads(1);NET=model()
    NET.load_state_dict(torch.load(path,map_location="cpu",weights_only=True));NET.eval()
def work(case):
    mode,i,groups,params=case
    r=run_groups(groups,NET,params=params)
    return {"mode":mode,"index":i,"params":asdict(params),**{k:v for k,v in r.items() if k!="trace"}}
def summarize(rows):
    reports=[t for r in rows for t in r["targets"]]
    ons=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_on"]
    offs=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_off"]
    yaws=[t["actual_on_yaw_deg"] for t in reports if t["actual_on_yaw_deg"] is not None]
    loaded=[t["loaded_pose_error_mm"] for t in reports if t["loaded_pose_error_mm"] is not None]
    target_poses=[t["actual_on_pose"] for t in reports if t["actual_on_pose"] is not None]
    skew=[]
    for r in rows:
        groups={}
        for m in r["score"]["matches"]:
            if m["type"]=="key_on":groups.setdefault(round(m["cue_s"],8),[]).append(m["actual_s"])
        skew.extend(1000*(max(x)-min(x)) for x in groups.values() if len(x)>1)
    starts={round(t["cue_s"],8) for t in reports}
    # Count cue phase per episode/group, not just distinct absolute timestamps across episodes.
    phase=[0]*5;prep=[]
    for r in rows:
        seen=set()
        for t in r["targets"]:
            k=round(t["cue_s"],8)
            if k in seen:continue
            seen.add(k);phase[int(round(k*1000))%5]+=1;prep.append(t["motion_prepare_s"])
    return {"episode_groups":len(prep),"phase_bins_0_to_4ms":phase,
      "prepare_median_s":float(np.median(prep)) if prep else None,
      "prepare_p95_s":float(np.percentile(prep,95)) if prep else None,
      "episodes":len(rows),"full_success":sum(r["success"] for r in rows),
      "requested_presses":sum(sum(map(len,r["requested_groups"])) for r in rows),
      "expected_events":sum(r["score"]["expected"] for r in rows),
      "matched_events":sum(len(r["score"]["matches"]) for r in rows),
      "missing_events":sum(len(r["score"]["missing"]) for r in rows),"extra_events":sum(len(r["score"]["extras"]) for r in rows),
      "black_key_targets":sum(t["black"] for t in reports),"white_key_targets":sum(not t["black"] for t in reports),
      "digits_used":sorted(set(t["digit"] for t in reports)),"keys_used":sorted(set(t["midi"] for t in reports)),
      "actual_on_yaw_min_deg":min(yaws,default=None),"actual_on_yaw_max_deg":max(yaws,default=None),
      "min_abs_on_yaw_deg":min(map(abs,yaws),default=None),
      "on_x_span_mm":1000*(max(t[0] for t in target_poses)-min(t[0] for t in target_poses)) if target_poses else None,
      "on_y_span_mm":1000*(max(t[1] for t in target_poses)-min(t[1] for t in target_poses)) if target_poses else None,
      "max_loaded_pose_error_mm":max(loaded,default=None),
      "max_loaded_yaw_error_deg":max((t["loaded_yaw_error_deg"] for t in reports if t["loaded_yaw_error_deg"] is not None),default=None),
      "max_ready_tip_error_mm":max((t["ready_tip_error_mm"] for t in reports),default=None),
      "peak_N":max(r["peak_N"] for r in rows),"peak_total_N":max(r["peak_total_N"] for r in rows),
      "force_breach_samples":sum(r["force_breach_samples"] for r in rows),"wrong_contacts":sum(r["wrong_contacts"] for r in rows),
      "nonpad_contacts":sum(r["nonpad_contacts"] for r in rows),"inter_finger_contacts":sum(r["inter_finger_contacts"] for r in rows),
      "all_rearmed":all(r["rearmed"] for r in rows),
      "max_simultaneous_skew_ms":max(skew,default=None),"simultaneous_groups":len(skew),
      "press_median_ms_after_ready":float(np.median(ons)) if ons else None,
      "press_p95_ms_after_ready":float(np.percentile(ons,95)) if ons else None,
      "release_median_ms":float(np.median(offs)) if offs else None,
      "release_p95_ms":float(np.percentile(offs,95)) if offs else None}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--policy",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);ap.add_argument("--suite",choices=("dev","test"),required=True)
    ap.add_argument("--workers",type=int,default=6);a=ap.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    seed,number=(DEV_SEED,4) if a.suite=="dev" else (TEST_SEED,25)
    cases=fixtures(seed,number);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.policy,)) as pool:
        for r in pool.map(work,cases,chunksize=1):
            rows.append(r)
            if len(rows)%5==0:print(len(rows),"/",len(cases),flush=True)
    summary=summarize(rows);per_mode={m:summarize([r for r in rows if r["mode"]==m]) for m in MODES}
    json_write(a.out,{"schema":"openhand.piano.p4.v1","suite":a.suite,"seed":seed,
        "policy_sha256":sha256(a.policy),"summary":summary,"per_mode":per_mode,"cases":rows,
        "provenance":provenance(),"scope":"Physical palm xyz+yaw, five 4-axis articulated digits; analytical palm trajectory and finger assignment, reused learned fingertip depth policy; nominal simulation only."})
    print(summary,{m:{k:v for k,v in s.items() if k in ("episodes","full_success","requested_presses","matched_events","wrong_contacts","nonpad_contacts","inter_finger_contacts","max_simultaneous_skew_ms")} for m,s in per_mode.items()},flush=True)
if __name__=="__main__":main()
