"""T2 thumb-index actual physics opposition pinch on a small supported low-profile block.

Reuses the 25-axis opposed-thumb hand from T0. Object has a true free joint,
gravity, finite mass and collision geometry. No equality/weld, direct object
forces or object position resets after setup. Other digits remain parked.
The initial reference is a force-feedback teacher, not a learned model.
"""
from __future__ import annotations
import argparse, math, time, collections
from dataclasses import asdict,dataclass
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import mujoco
from .piano_p4 import (augment_mobile, FINGERS,THUMB_JOINTS,THUMB_FLEX_JOINTS,
    JOINTS,ORIGIN,PARK,THUMB_PARK,PALM_NAMES,PALM_RANGES,rot,lerp,ik)
from .common import json_write,provenance

DT=.001
CONTROL_DT=.005
THUMB_POSE=np.array([-.25,0.,.25,.40,.20])
FORCE_CAP=4.
TARGET_FORCE=.60
HEIGHT=.030
PAD_CLEAR=.003

@dataclass(frozen=True)
class ObjectSpec:
    half:float=.006
    mass:float=.010
    friction:float=.90
    dx:float=0.
    dy:float=0.

def scene_xml(spec:ObjectSpec):
    root=ET.Element("mujoco",model="thumb_index_pinch")
    ET.SubElement(root,"compiler",angle="radian",autolimits="true")
    ET.SubElement(root,"option",timestep=".001",gravity="0 0 -9.81",integrator="implicitfast",
        cone="elliptic",solver="Newton",iterations="60")
    world=ET.SubElement(root,"worldbody")
    # Object starts supported at the calibrated reachable pinch center.
    center=np.array([-.0202+spec.dx,.02047+spec.dy,.1141])
    top=center[2]-spec.half*.60
    ET.SubElement(world,"geom",name="support_table",type="box",pos=f"-.018 .020 {top-.008:.9g}",
        size=".060 .050 .008",rgba=".35 .39 .42 1",contype="128",conaffinity="3",
        friction=".75 .01 .001",solref=".004 1")
    obj=ET.SubElement(world,"body",name="pinch_object",pos=" ".join(map(str,center)))
    ET.SubElement(obj,"freejoint",name="object_free")
    ET.SubElement(obj,"geom",name="object_cube",type="box",size=f"{spec.half} {spec.half} {spec.half*.60}",
        mass=str(spec.mass),rgba=".93 .64 .18 1",contype="1",conaffinity="130",
        friction=f"{spec.friction} .015 .002",solref=".004 1")
    return augment_mobile(ET.tostring(root,encoding="unicode"),[],FINGERS,True),top

class PinchRig:
    def __init__(self,spec=ObjectSpec()):
        self.spec=spec;self.xml,self.table_top=scene_xml(spec)
        self.model=mujoco.MjModel.from_xml_string(self.xml);self.data=mujoco.MjData(self.model)
        self.palm_body=int(self.model.body("moving_palm").id);self.object_body=int(self.model.body("pinch_object").id)
        self.obj_geom=int(self.model.geom("object_cube").id);self.table_geom=int(self.model.geom("support_table").id)
        j=[int(self.model.joint(f"palm_{n}").id) for n in PALM_NAMES]
        self.pq=self.model.jnt_qposadr[j];self.pa=[int(self.model.actuator(f"palm_{n}_servo").id) for n in PALM_NAMES]
        self.fq={};self.fa={};self.tip={};self.pad={};self.owner={};self.roots={};self.links={}
        for d in FINGERS:
            pre=f"finger_{d}";names=THUMB_JOINTS if d==0 else ("splay",*JOINTS)
            flex=THUMB_FLEX_JOINTS if d==0 else JOINTS
            js=[int(self.model.joint(f"{pre}_{n}_hinge").id) for n in names]
            self.fq[d]=self.model.jnt_qposadr[js]
            self.fa[d]=[int(self.model.actuator(f"{pre}_{n}_servo").id) for n in names]
            self.tip[d]=int(self.model.site(f"{pre}_tip").id);self.pad[d]=int(self.model.geom(f"{pre}_pad").id)
            self.links[d]=[int(self.model.body(f"{pre}_{j}").id) for j in flex];self.roots[d]=self.links[d][0]
            for name in [f"{pre}_{j}_link" for j in flex]+[f"{pre}_pad"]:
                self.owner[int(self.model.geom(name).id)]=d
        self.palm_geom=int(self.model.geom("palm_shell").id);self.wrong_geoms=collections.Counter()
        self.data.qpos[self.pq]=0.;self.data.ctrl[self.pa]=0.
        for d in FINGERS:
            q=THUMB_POSE.copy() if d==0 else PARK.copy()
            if d!=0:q[0]=-.30
            self.data.qpos[self.fq[d]]=q;self.data.ctrl[self.fa[d]]=q
        mujoco.mj_forward(self.model,self.data)
        self.initial_gap=.028
        target=self.site(0)+[self.initial_gap,0,0]
        q=self.index_ik(target)
        self.data.qpos[self.fq[1]]=q;self.data.ctrl[self.fa[1]]=q
        mujoco.mj_forward(self.model,self.data)
        for _ in range(250):mujoco.mj_step(self.model,self.data)
        self.data.time=0.
        self.object_start=self.object_pos()
    def site(self,d):return self.data.site_xpos[self.tip[d]].copy()
    def object_pos(self):return self.data.xpos[self.object_body].copy()
    def palm_pose(self):return np.r_[self.data.xpos[self.palm_body],self.data.qpos[self.pq[-1]]]
    def index_ik(self,target):
        root=self.data.xpos[self.roots[1]]
        local=rot(-self.palm_pose()[3])@(np.asarray(target[:2])-root[:2])
        yaw=math.atan2(-local[0],local[1])
        if abs(yaw)>.52:raise ValueError("index splay unreachable")
        return np.r_[yaw,ik(float(np.linalg.norm(local)),float(target[2]),base_y=0.,base_z=float(root[2]))]
    def set_index_gap(self,gap):
        target=self.site(0)+[gap,0,0]
        self.data.ctrl[self.fa[1]]=self.index_ik(target)
    def set_height(self,h):
        pose=ORIGIN.copy();pose[2]+=h
        self.data.ctrl[self.pa]=pose-ORIGIN
    def contacts(self):
        forces=np.zeros(2);support=0.;bad=0;inter=0;table_contact=0;f=np.zeros(6)
        for i,c in enumerate(self.data.contact):
            a,b=int(c.geom1),int(c.geom2)
            mujoco.mj_contactForce(self.model,self.data,i,f);v=float(f[0])
            if v<=1e-5:continue
            da,db=self.owner.get(a),self.owner.get(b)
            if da is not None and db is not None and da!=db:inter+=1
            if self.obj_geom in (a,b):
                other=b if a==self.obj_geom else a
                if other==self.table_geom:support+=v
                elif other in (self.pad[0],self.pad[1]):
                    forces[0 if other==self.pad[0] else 1]+=v
                else:
                    bad+=1;self.wrong_geoms[self.model.geom(other).name]+=1
            if self.table_geom in (a,b):
                other=b if a==self.table_geom else a
                if other in self.owner or other==self.palm_geom:table_contact+=1
        return forces,support,bad,inter,table_contact

def teacher_delta(obs):
    # force error in N; delta millimeters per controller tick. Acquisition
    # progresses until two-sided force, followed by bounded feedback.
    mode,actual_gap,ft,fi,goal,half,mass,slip=map(float,obs)
    if mode<.5: return .20
    if min(ft,fi)<.025:return -.18
    return float(np.clip(.13*(.5*(ft+fi)-goal),-.15,.15))

def run_pinch(spec=ObjectSpec(),policy=None,record=False,trace=False):
    p=PinchRig(spec);gap=p.initial_gap
    f,support,*_=p.contacts();peak=0.;sum_peak=0.;wrong=inter=table=0;breach=0;wrong_by_phase=collections.Counter()
    examples=[];rows=[];hold_good=hold_steps=0;hold_obj=[];hold_rel=[]
    acquired_s=None;release_contacts=0;min_gap=2*spec.half+.005
    # 0.0–1.0 close, 1.0–1.5 lift, 1.5–2.2 hold, 2.2–2.7 lower,
    # 2.7–3.4 release and settle. Motion only through palm position servo.
    baseline=p.object_start.copy();error=None
    release_origin=None
    for i in range(round(3.7/DT)):
        t=i*DT;active=t<2.7
        if t<1.:phase="pinch";height=0.
        elif t<1.5:phase="lift";height=float(lerp(0.,HEIGHT,(t-1.)/.5))
        elif t<2.2:phase="hold";height=HEIGHT
        elif t<2.7:phase="lower";height=float(lerp(HEIGHT,0.,(t-2.2)/.5))
        else:phase="release";height=0.
        if i%round(CONTROL_DT/DT)==0:
            actual_gap=(p.site(1)[0]-p.site(0)[0])*1000
            rel=p.object_pos()[2]-p.palm_pose()[2]
            obs=np.array([float(active),actual_gap,float(f[0]),float(f[1]),TARGET_FORCE,
                          spec.half*1000,spec.mass*1000,1000*(rel-(baseline[2]-ORIGIN[2]))],dtype=np.float32)
            oldgap=gap
            delta=teacher_delta(obs) if policy is None else float(policy(obs))
            if not active:delta=max(delta,.10)
            if max(f)>3.:delta=max(delta,.15)
            gap=float(np.clip(gap+np.clip(delta,-.22,.22)*.001,min_gap,p.initial_gap))
            if record:examples.append((obs.tolist(),(gap-oldgap)*1000))
            try:
                if active:p.set_index_gap(gap)
                else:
                    if release_origin is None:release_origin=p.site(0).copy()
                    # Open index first on a stationary world reference, then
                    # retract thumb away from the supported object. Moving
                    # both relative to the thumb during opening can re-grip.
                    p.data.ctrl[p.fa[1]]=p.index_ik(release_origin+[gap,0,0])
                    if t>=3.05:
                        open_thumb=THUMB_POSE.copy();open_thumb[0]=.18
                        p.data.ctrl[p.fa[0]]=lerp(THUMB_POSE,open_thumb,(t-3.05)/.25)
                p.set_height(height)
            except ValueError as e:error=str(e);break
        mujoco.mj_step(p.model,p.data)
        f,support,b,c,tb=p.contacts();peak=max(peak,float(max(f)));sum_peak=max(sum_peak,float(sum(f)))
        wrong+=b;wrong_by_phase[phase]+=b;inter+=c;table+=tb;breach+=int(max(f)>FORCE_CAP)
        if acquired_s is None and min(f)>.08:acquired_s=p.data.time
        obj=p.object_pos();palm=p.palm_pose()
        if phase=="hold" and t>=1.6:
            hold_steps+=1
            hold_good+=int(obj[2]-baseline[2]>=.020 and support<.02 and min(f)>.05)
            hold_obj.append(obj.tolist());hold_rel.append((obj-palm[:3]).tolist())
        if t>=3.55:release_contacts+=int(max(f)>.02)
        if trace and (i%10==0):
            rows.append({"t":float(p.data.time),"phase":phase,"palm":palm.tolist(),
                "fingers":[{"id":d,"q":p.data.qpos[p.fq[d]].tolist(),
                  "links":[p.data.xpos[x].tolist() for x in p.links[d]]+[p.site(d).tolist()]} for d in FINGERS],
                "object":obj.tolist(),"object_rotation":p.data.xmat[p.object_body].reshape(3,3).tolist(),"force_N":f.tolist(),"support_N":support,"gap_mm":gap*1000})
    final=p.object_pos()
    objj=int(p.model.joint("object_free").id)
    dv=int(p.model.jnt_dofadr[objj]);final_vel=float(np.linalg.norm(p.data.qvel[dv:dv+3]))
    hold_rel=np.array(hold_rel);slip=float(np.max(np.linalg.norm(hold_rel-hold_rel[0],axis=1))) if len(hold_rel) else 9.
    lifted=float(max((x[2]-baseline[2] for x in hold_obj),default=0.))
    returned=bool(abs(final[2]-baseline[2])<.002 and np.linalg.norm(final[:2]-baseline[:2])<.02 and support>.005 and final_vel<.02 and release_contacts==0)
    hold=bool(hold_steps>0 and hold_good/hold_steps>=.95 and slip<=.003)
    success=bool(error is None and acquired_s is not None and acquired_s<1. and hold and returned and
                 not(wrong or inter or table or breach) and p.data.time>=3.69)
    return {"success":success,"error":error,"spec":asdict(spec),"duration_s":float(p.data.time),
       "acquired_s":acquired_s,"lift_m":lifted,"hold_good_samples":hold_good,"hold_samples":hold_steps,
       "hold_slip_m":slip,"returned_released":returned,"final_velocity_m_s":final_vel,
       "peak_per_pad_N":peak,"peak_pair_N":sum_peak,"force_breach_samples":breach,
       "wrong_object_contacts":wrong,"wrong_geoms":dict(p.wrong_geoms),"wrong_by_phase":dict(wrong_by_phase),"inter_finger_contacts":inter,"hand_table_contacts":table,
       "final_object":final.tolist(),"start_object":baseline.tolist(),"final_support_N":support,
       "release_contact_samples":release_contacts,"examples":examples,"trace":rows}
