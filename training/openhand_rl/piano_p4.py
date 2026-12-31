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
from .piano import Piano, PianoKeyParams, piano_geometry
from .piano_p1 import (FINGER_LENGTHS,PAD_RADIUS,PHYSICS_DT,CONTROL_DT,
                       JOINTS,LIMITS,TORQUES,KP,KV,ik)
from .piano_p1_train import model
from .piano_acceptance import Cue,match_events,CONTACT_CAP_N
from .common import json_write,sha256,provenance

FINGERS=tuple(range(5))
OFFSETS=np.array([-.047,-.0235,0,.0235,.047])
ORIGIN=np.array([0.,-.04,.14,0.])
PARK=np.array([0.,-.3,.35,.25])  # splay/MCP/PIP/DIP
PALM_NAMES=("x","y","z","yaw")
PALM_RANGES=((-0.48,.48),(-.11,.18),(-.075,.035),(-.60,.60))
SPLAY_LIMIT=.52
KEY_MIN,KEY_MAX=48,79
LIFT_Z=.135
DEV_SEED=20270115
TEST_SEED=20270116

def rot(yaw):
    c,s=math.cos(yaw),math.sin(yaw);return np.array([[c,-s],[s,c]])

def augment_mobile(xml,keys,digits=FINGERS):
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
          kp="4" if yaw else "800",kv=".25" if yaw else "25",
          ctrlrange=" ".join(map(str,rg)),forcerange="-2 2" if yaw else "-24 24")
    bits=[4<<i for i in digits]
    for digit,bit in zip(digits,bits):
        prefix=f"finger_{digit}";parent=palm
        typ=2|bit;aff=1|sum(b for b in bits if b!=bit)
        for i,(j,length,limits) in enumerate(zip(JOINTS,FINGER_LENGTHS,LIMITS)):
            pos=f"{OFFSETS[digit]:.10g} 0 0" if i==0 else f"0 {FINGER_LENGTHS[i-1]} 0"
            b=ET.SubElement(parent,"body",name=f"{prefix}_{j}",pos=pos,gravcomp="1")
            if i==0:
                ET.SubElement(b,"joint",name=f"{prefix}_splay_hinge",type="hinge",axis="0 0 1",
                    range=f"{-SPLAY_LIMIT} {SPLAY_LIMIT}",damping=".001",armature=".00003")
            ET.SubElement(b,"joint",name=f"{prefix}_{j}_hinge",type="hinge",axis="-1 0 0",
                range=" ".join(map(str,limits)),damping=".0008",armature=".000025")
            start=.004 if i==0 else .002;end=length-(.006 if i==2 else .003)
            ET.SubElement(b,"geom",name=f"{prefix}_{j}_link",type="capsule",
                fromto=f"0 {start} 0 0 {end} 0",size=str([.006,.005,.0035][i]),
                mass=str([.012,.008,.005][i]),rgba=".66 .71 .78 1",contype=str(typ),
                conaffinity=str(aff),solref=".004 1",friction=".65 .01 .001")
            parent=b
        ET.SubElement(parent,"geom",name=f"{prefix}_pad",type="sphere",
            pos=f"0 {FINGER_LENGTHS[-1]} 0",size=str(PAD_RADIUS),mass=".003",
            rgba=".75 .62 .43 1",contype=str(typ),conaffinity=str(aff),solref=".004 1",friction=".65 .01 .001")
        ET.SubElement(parent,"site",name=f"{prefix}_tip",pos=f"0 {FINGER_LENGTHS[-1]} 0",size=".001")
        ET.SubElement(act,"position",name=f"{prefix}_splay_servo",joint=f"{prefix}_splay_hinge",
            kp="2.5",kv=".024",ctrlrange=f"{-SPLAY_LIMIT} {SPLAY_LIMIT}",forcerange="-.085 .085")
        for j,g,v,t,l in zip(JOINTS,KP,KV,TORQUES,LIMITS):
            ET.SubElement(act,"position",name=f"{prefix}_{j}_servo",joint=f"{prefix}_{j}_hinge",
                kp=str(g),kv=str(v),ctrlrange=" ".join(map(str,l)),forcerange=f"{-t} {t}")
    return ET.tostring(root,encoding="unicode")

class MovingPiano(Piano):
    def __init__(self,params=PianoKeyParams(),digits=FINGERS):
        self.digits=tuple(digits)
        super().__init__(first=KEY_MIN,last=KEY_MAX,params=params,dt=PHYSICS_DT,
            augment_xml=lambda xml,keys:augment_mobile(xml,keys,self.digits))
        self.palm_body=int(self.model.body("moving_palm").id)
        js=[int(self.model.joint(f"palm_{n}").id) for n in PALM_NAMES]
        self.pq=self.model.jnt_qposadr[js];self.pv=self.model.jnt_dofadr[js]
        self.pa=[int(self.model.actuator(f"palm_{n}_servo").id) for n in PALM_NAMES]
        self.fq={};self.fv={};self.fa={};self.tip={};self.pad={};self.owner={};self.roots={}
        for d in self.digits:
            prefix=f"finger_{d}";names=("splay",*JOINTS)
            js=[int(self.model.joint(f"{prefix}_{j}_hinge").id) for j in names]
            self.fq[d]=self.model.jnt_qposadr[js];self.fv[d]=self.model.jnt_dofadr[js]
            self.fa[d]=[int(self.model.actuator(f"{prefix}_{j}_servo").id) for j in names]
            self.tip[d]=int(self.model.site(f"{prefix}_tip").id)
            self.pad[d]=int(self.model.geom(f"{prefix}_pad").id)
            self.roots[d]=int(self.model.body(f"{prefix}_mcp").id)
            for name in [f"{prefix}_{j}_link" for j in JOINTS]+[f"{prefix}_pad"]:
                self.owner[int(self.model.geom(name).id)]=d
        self.reset_hand()
    def reset_hand(self):
        self.reset(settle_s=0.)
        self.data.qpos[self.pq]=0;self.data.ctrl[self.pa]=0
        for d in self.digits:
            self.data.qpos[self.fq[d]]=PARK;self.data.ctrl[self.fa[d]]=PARK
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
    def target(self,n):
        k=self.geometry[n];return np.array([k.x_m,k.reference_y_m+.005,k.top_z_m+PAD_RADIUS])
    def plan(self,d,n,yaw):
        """Align selected digit's root with reachable sagittal target at nonzero yaw."""
        key=self.target(n)
        root_xy=key[:2]-[0,.060]
        palm_xy=root_xy-rot(yaw)@np.array([OFFSETS[d],0.])
        pose=np.r_[palm_xy,key[2]-PAD_RADIUS+.04,yaw]
        return pose
    def inverse(self,d,target):
        # Actual measured palm transform, not only nominal waypoint.
        root=self.data.xpos[self.roots[d]]
        local=rot(-self.palm_pose()[3])@(np.asarray(target[:2])-root[:2])
        angle=math.atan2(-local[0],local[1]);distance=float(np.linalg.norm(local))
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

def lerp(a,b,u):
    t=float(np.clip(u,0.,1.));t=t*t*(3.-2.*t)
    return np.asarray(a)+(np.asarray(b)-np.asarray(a))*t

def run_targets(targets,net,params=PianoKeyParams(),digits=FINGERS,trace=False):
    return run_groups([[t] for t in targets],net,params,digits,trace)

def run_groups(groups,net,params=PianoKeyParams(),digits=FINGERS,trace=False):
    """Execute actual move/press groups, with independently learned finger actions.

    Sequential single targets, or selected simultaneous groups, all require a
    common physical palm pose and nonzero actual yaw during each contact.
    """
    p=MovingPiano(params,digits);rows=[];cues=[];reports=[]
    peak=total_peak=0.;wrong=nonpad=inter=breach=0;inter_peak=0.
    max_pos_error=0.;max_yaw_error=0.;motion=[];failed=None
    phase="setup";assign={}
    def step():
        nonlocal peak,total_peak,wrong,nonpad,inter,breach,inter_peak
        ev=p.step();f=max(p._contact.values());peak=max(peak,f);total_peak=max(total_peak,sum(p._contact.values()))
        breach+=int(f>CONTACT_CAP_N);w,b,c,k=p.contacts(assign);wrong+=w;nonpad+=b;inter+=c;inter_peak=max(inter_peak,k)
        if trace and (round(p.data.time/p.dt)%10==0 or ev):
            rows.append({"t":p.data.time,"phase":phase,"palm":p.palm_pose().tolist(),
                "fingers":[{"id":d,"q":p.data.qpos[p.fq[d]].tolist(),"ctrl":p.data.ctrl[p.fa[d]].tolist(),
                  "links":[p.data.xpos[int(p.model.body(f"finger_{d}_{j}").id)].tolist() for j in JOINTS]+
                    [p.data.site_xpos[p.tip[d]].tolist()]} for d in digits],
                "contacts":[{"key":n,"force_N":p._contact[n],"depth_mm":p.depth_m(n)*1000} for n in p.notes if p._contact[n]>.001 or p.depth_m(n)>.001],
                "events":ev})
    def move_palm(dst,period):
        nonlocal phase
        src=p.palm_pose();motion.append({"from":src.tolist(),"to":np.asarray(dst).tolist()})
        for i in range(round(period/p.dt)):
            if i%round(CONTROL_DT/p.dt)==0:p.set_palm(lerp(src,dst,(i+1)*p.dt/period))
            step()
        p.set_palm(dst)
        for _ in range(160):step()
    def move_digits(dst,period):
        src={d:p.data.qpos[p.fq[d]].copy() for d in dst}
        for i in range(round(period/p.dt)):
            if i%round(CONTROL_DT/p.dt)==0:
                for d,t in dst.items():p.set_digit(d,lerp(src[d],t,(i+1)*p.dt/period))
            step()
        for d,t in dst.items():p.set_digit(d,t)
        for _ in range(80):step()
    try:
        for group in groups:
            d0,n0,yaw,_=sorted(group,key=lambda t:t[0])[len(group)//2]
            if any(t[2]!=yaw for t in group):raise ValueError("group yaw must be common")
            if len({t[0] for t in group})!=len(group) or len({t[1] for t in group})!=len(group):
                raise ValueError("duplicate finger/key in group")
            goal=p.plan(d0,n0,yaw);phase="park";assign={}
            move_digits({i:PARK for i in digits},.14)
            phase="lift";loc=p.palm_pose();move_palm(np.r_[loc[:2],LIFT_Z,loc[3]],.22)
            phase="shift";move_palm(np.r_[goal[:2],LIFT_Z,goal[3]],.43)
            phase="lower";move_palm(goal,.26)
            err=p.palm_pose()-goal;poserr=float(np.linalg.norm(err[:3])*1000)
            yawerr=abs(float(err[3])*180/math.pi);max_pos_error=max(max_pos_error,poserr);max_yaw_error=max(max_yaw_error,yawerr)
            target={d:p.target(n) for d,n,yaw,speed in group}
            rest={d:v+np.array([0.,0.,.004]) for d,v in target.items()}
            zrest={d:v[2] for d,v in rest.items()};ztarget={d:v[2]-.0092 for d,v in target.items()};pos=zrest.copy()
            phase="align";move_digits({d:p.inverse(d,r) for d,r in rest.items()},.20)
            ready_error={d:float(np.linalg.norm(p.data.site_xpos[p.tip[d]]-r)*1000) for d,r in rest.items()}
            phase="press";assign={d:n for d,n,_,_ in group};on=p.data.time
            off=on+.40;cues.extend(Cue(n,on,off) for d,n,yaw,speed in group)
            on_poses={d:None for d,n,_,_ in group};max_digit_force={d:0. for d,n,_,_ in group};end=off+.28
            for i in range(round((end-on)/p.dt)):
                active=p.data.time<off
                phase="press" if active else "release"
                if i%round(CONTROL_DT/p.dt)==0:
                    obs=[]
                    for d,n,_,speed in group:
                        obs.append([float(active),speed/.2,(pos[d]-ztarget[d])/.014,(zrest[d]-pos[d])/.014,
                          (p.data.site_xpos[p.tip[d]][2]-zrest[d])/.014,
                          *p.data.qpos[p.fq[d][1:]],*(p.data.qvel[p.fv[d][1:]]/10),
                          p.depth_m(n)/.01,p.velocity_m_s(n)/.25,p._contact[n]/4])
                    with torch.no_grad():actions=net(torch.tensor(obs,dtype=torch.float32)).flatten().numpy()
                    for (d,n,_,speed),action in zip(group,actions):
                        lim=speed*CONTROL_DT*1000 if active else .8
                        delta=float(np.clip(action,-lim,.8))*.001
                        if active and p._contact[n]>3.:delta=max(delta,.0003)
                        pos[d]=float(np.clip(pos[d]+delta,ztarget[d],zrest[d]))
                        point=target[d].copy();point[2]=pos[d];p.set_digit(d,p.inverse(d,point))
                old=len(p.events);step()
                for d,n,_,_ in group:
                    max_digit_force[d]=max(max_digit_force[d],p._contact[n])
                    if any(e["type"]=="key_on" and e["midi"]==n for e in p.events[old:]):
                        on_poses[d]=p.palm_pose().tolist()
            for d,n,_,_ in group:
                on_pose=on_poses[d];on_yaw=float(on_pose[3]*180/math.pi) if on_pose else None
                on_error=np.array(on_pose)-goal if on_pose else None
                reports.append({"digit":d,"midi":n,"black":not p.geometry[n].white,"planned_pose":goal.tolist(),
                    "pose_error_mm":poserr,"yaw_error_deg":yawerr,"ready_tip_error_mm":ready_error[d],
                    "actual_on_pose":on_pose,"actual_on_yaw_deg":on_yaw,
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
    success=bool(failed is None and len(reports)==sum(map(len,groups)) and pose_ok and
        not(score["missing"] or score["extras"] or wrong or nonpad or inter or breach) and rearmed)
    return {"success":success,"failure":failed,"score":score,"events":p.events,"targets":reports,
        "requested_groups":[[list(t) for t in g] for g in groups],"peak_N":peak,"peak_total_N":total_peak,
        "wrong_contacts":wrong,"nonpad_contacts":nonpad,"inter_finger_contacts":inter,
        "inter_finger_peak_N":inter_peak,"force_breach_samples":breach,"rearmed":bool(rearmed),
        "max_pose_error_mm":max_pos_error,"max_yaw_error_deg":max_yaw_error,
        "motion":motion,"trace":rows}
