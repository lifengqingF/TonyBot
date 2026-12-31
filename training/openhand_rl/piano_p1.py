"""P1 articulated index-finger contact rig, fixed palm and three driven hinges.

This is a simplified anthropomorphic rigid-link index finger (MCP/PIP/DIP),
not the prior radial grasp proxy. Geometry and forces are simulation-only.
"""
from __future__ import annotations
import math
from xml.etree import ElementTree as ET
import numpy as np
import mujoco
from .piano import Piano,PianoKeyParams
from .piano_acceptance import Cue,match_events,CONTACT_CAP_N

FINGER_LENGTHS=(.045,.025,.018)
BASE_Y=-.040
BASE_Z=.080
PAD_RADIUS=.004
DIP_TARGET=.25
TARGET_Y=.020
CONTROL_DT=.005
PHYSICS_DT=.001
NOTE=62
# Actual contact geometry: no artificial key force or direct key position.
JOINTS=("mcp","pip","dip")
LIMITS=((-0.55,1.35),(0.,2.10),(0.,1.35))
TORQUES=(.095,.065,.042)
KP=(2.5,1.8,1.2)
KV=(.026,.018,.012)

def ik(y,z,base_y=BASE_Y,base_z=BASE_Z):
    """Two-link sagittal IK plus fixed DIP angle; return 3 joint angles."""
    a,b,c=FINGER_LENGTHS
    length=math.sqrt(b*b+c*c+2*b*c*math.cos(DIP_TARGET))
    offset=math.atan2(c*math.sin(DIP_TARGET),b+c*math.cos(DIP_TARGET))
    y,z=y-base_y,base_z-z
    co=(y*y+z*z-a*a-length*length)/(2*a*length)
    if not -1.0<=co<=1.0:raise ValueError("unreachable fingertip target")
    flex=math.acos(co)
    shoulder=math.atan2(z,y)-math.atan2(length*math.sin(flex),a+length*math.cos(flex))
    angles=np.array([shoulder,flex-offset,DIP_TARGET])
    if any(not lo<=x<=hi for x,(lo,hi) in zip(angles,LIMITS)):raise ValueError(f"joint-limit target {angles}")
    return angles

def fk(q,base_y=BASE_Y,base_z=BASE_Z):
    angles=np.cumsum(q);l=np.asarray(FINGER_LENGTHS)
    return np.array([base_y+np.dot(l,np.cos(angles)),base_z-np.dot(l,np.sin(angles))])

def augment(xml,keys,note=NOTE,base_y=BASE_Y,base_z=BASE_Z):
    root=ET.fromstring(xml);world=root.find("worldbody")
    key=next(k for k in keys if k.midi==note)
    palm=ET.SubElement(world,"body",name="hand_palm",pos=f"{key.x_m:.9g} {base_y-.018} {base_z}")
    ET.SubElement(palm,"geom",name="palm_shell",type="box",size=".012 .018 .008",
        rgba=".55 .63 .74 1",contype="2",conaffinity="1")
    parent=palm
    for i,(j,length,limits) in enumerate(zip(JOINTS,FINGER_LENGTHS,LIMITS)):
        pos=.018 if i==0 else FINGER_LENGTHS[i-1]
        b=ET.SubElement(parent,"body",name=f"index_{j}",pos=f"0 {pos} 0",gravcomp="1")
        ET.SubElement(b,"joint",name=f"index_{j}_hinge",type="hinge",axis="-1 0 0",
            range=" ".join(map(str,limits)),damping=".0008",armature=".000025")
        # Phalanges can contact keys; fingertip sphere independently identified.
        start=.004 if i==0 else .002
        end=length-(.006 if i==2 else .003)
        ET.SubElement(b,"geom",name=f"index_{j}_link",type="capsule",
            fromto=f"0 {start} 0 0 {end} 0",size=str([.006,.005,.0035][i]),
            mass=str([.012,.008,.005][i]),rgba=".66 .71 .78 1",
            contype="2",conaffinity="1",solref=".004 1",friction=".65 .01 .001")
        parent=b
    ET.SubElement(parent,"geom",name="index_pad",type="sphere",pos=f"0 {FINGER_LENGTHS[-1]} 0",
        size=str(PAD_RADIUS),mass=".003",rgba=".75 .62 .43 1",contype="2",conaffinity="1",
        solref=".004 1",friction=".65 .01 .001")
    ET.SubElement(parent,"site",name="index_tip",pos=f"0 {FINGER_LENGTHS[-1]} 0",size=".001")
    act=ET.SubElement(root,"actuator")
    for j,g,v,t,l in zip(JOINTS,KP,KV,TORQUES,LIMITS):
        ET.SubElement(act,"position",name=f"index_{j}_servo",joint=f"index_{j}_hinge",
          kp=str(g),kv=str(v),ctrlrange=" ".join(map(str,l)),forcerange=f"{-t} {t}")
    return ET.tostring(root,encoding="unicode")

class ArticulatedPiano(Piano):
    def __init__(self,params=PianoKeyParams(),note=NOTE,base_y=BASE_Y,base_z=BASE_Z):
        self.note=note;self.base_y=base_y;self.base_z=base_z
        super().__init__(first=60,last=64,params=params,dt=PHYSICS_DT,
          augment_xml=lambda xml,keys:augment(xml,keys,note,base_y,base_z))
        joints=[int(self.model.joint(f"index_{j}_hinge").id) for j in JOINTS]
        self.fq=self.model.jnt_qposadr[joints];self.fv=self.model.jnt_dofadr[joints]
        self.tip_site=int(self.model.site("index_tip").id)
        self.pad=int(self.model.geom("index_pad").id)
        self.rest_z=self.geometry[note].top_z_m+PAD_RADIUS+.004
        self.rest=ik(TARGET_Y,self.rest_z,base_y,base_z)
        self.reset_finger()
    def reset_finger(self):
        self.reset(settle_s=0.)
        self.data.qpos[self.fq]=self.rest;self.data.ctrl[:]=self.rest
        mujoco.mj_forward(self.model,self.data)
        for _ in range(120):self.step()
        self.data.time=0.;self.events.clear()
    def set_pose(self,y,z):
        self.data.ctrl[:]=ik(y,z,self.base_y,self.base_z)
    def actual_tip(self):
        return self.data.site_xpos[self.tip_site].copy()
    def contacts_at(self):
        contacts=[]
        f=np.zeros(6)
        for i,c in enumerate(self.data.contact):
            a,b=int(c.geom1),int(c.geom2)
            key=self.key_geoms.get(a,self.key_geoms.get(b))
            if key is None:continue
            mujoco.mj_contactForce(self.model,self.data,i,f)
            contacts.append((key,a==self.pad or b==self.pad,float(f[0])))
        return contacts

def teacher_trial(speed=.08,params=PianoKeyParams(),on=.17,hold=.45,base_y=BASE_Y,base_z=BASE_Z,
                  depth=.0092,trace=False,policy=None,record=False):
    p=ArticulatedPiano(params,base_y=base_y,base_z=base_z)
    off=on+hold;end=off+.45
    zrest=p.rest_z;ztarget=p.geometry[p.note].top_z_m+PAD_RADIUS-depth
    # A bounded motion trajectory with contact feedback. Release may be faster
    # than press; both target and measured pose stay in meters.
    pos=zrest;peak=0.;wrong=nonpad=breach=0;rows=[];examples=[]
    for i in range(round(end/p.dt)):
        t=i*p.dt;active=on<=t<off
        if i%round(CONTROL_DT/p.dt)==0:
            # Semantic command, proprioception, measured key state and contact
            # force. Model predicts next fingertip depth increment, not direct
            # key force or arbitrary key position. IK and low-level servo remain.
            features=np.array([float(active),speed/.2,(pos-ztarget)/.014,(zrest-pos)/.014,
               (p.actual_tip()[2]-zrest)/.014,*p.data.qpos[p.fq],*(p.data.qvel[p.fv]/10),
               p.depth_m(p.note)/.01,p.velocity_m_s(p.note)/.25,p._contact[p.note]/4],dtype=np.float32)
            if active:
                if p._contact[p.note]>3.:desired=min(zrest,pos+.0003)
                else:desired=max(ztarget,pos-speed*CONTROL_DT)
            else:desired=min(zrest,pos+.16*CONTROL_DT)
            if record:examples.append((features.tolist(),(desired-pos)*1000))
            if policy is None:pos=desired
            else:
                # Same physical limits at runtime; no teacher velocity schedule
                # in learned inference. Soft contact guard and bounded travel.
                # The requested speed is an explicit actuator travel envelope,
                # not a teacher action: the network still chooses any slower
                # command and can move either direction. Prevent learned
                # overspeed from crossing the target velocity band.
                downward_limit=speed*CONTROL_DT*1000 if active else .8
                delta=float(np.clip(policy(features),-downward_limit,.8))*.001
                if not np.isfinite(delta):raise ValueError("non-finite policy action")
                if active and p._contact[p.note]>3.:delta=max(delta,.0003)
                pos=float(np.clip(pos+delta,ztarget,zrest))
            p.set_pose(TARGET_Y,pos)
        new=p.step()
        cur=max(p._contact.values());peak=max(peak,cur);breach+=int(cur>CONTACT_CAP_N)
        contacts=p.contacts_at()
        wrong+=int(any(k!=p.note and f>1e-5 for k,pad,f in contacts))
        nonpad+=int(any(not pad and f>1e-5 for k,pad,f in contacts))
        if trace and (i%5==0 or new):rows.append({"t":p.data.time,"target_z":pos,
          "tip":p.actual_tip().tolist(),"q":p.data.qpos[p.fq].tolist(),"qd":p.data.qvel[p.fv].tolist(),
          "command":p.data.ctrl.tolist(),"depth_mm":1000*p.depth_m(p.note),
          "key_velocity_mm_s":1000*p.velocity_m_s(p.note),"force_N":p._contact[p.note],"events":new})
    score=match_events([Cue(p.note,on,off)],p.events)
    rearmed=all(p.depth_m(n)<.001 and not p._pressed[n] for n in p.notes)
    velocity=[e["velocity_mm_s"] for e in p.events if e["type"]=="key_on"]
    return dict(success=not(score["missing"] or score["extras"] or breach or wrong or nonpad) and rearmed,
        score=score,events=p.events,peak_N=peak,force_breach_samples=breach,wrong_samples=wrong,
        nonpad_samples=nonpad,rearmed=rearmed,key_on_velocity_mm_s=velocity,trace=rows,
        final_tip=p.actual_tip().tolist(),depth_mm=1000*p.depth_m(p.note),examples=examples)
