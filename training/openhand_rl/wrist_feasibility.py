"""Isolated five-finger / wrist feasibility plant. Simulation assumptions only.

Four-finger variant extends original Model T with one yaw hinge; five-finger
variant is a radial *proxy*, not an anthropomorphic hardware design. Physics
and policy baselines remain unchanged. Measure local slip and world rotation
separately. No real hardware limits are asserted.
"""
from __future__ import annotations
import argparse, copy, json, math, time
from collections import deque
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import mujoco
from .model import make_xml,Scenario,Plant,CAMERAS,RADIUS,LIFT_GOAL,MAX_DRIVE,TENSION_CAP,vector,smooth
from .env import DEFAULT_CONTROL_DT,MAX_DELTA
from .semantic import build_features,plant_features,project,POSITION_SCALE_M,SIZE_SCALE_M
from .common import json_write,provenance,sha256
from .goal_hybrid import TargetNet,HybridPolicy
import torch

WRIST_MAX_RATE=math.radians(60)
WRIST_RANGE=math.radians(110)
SIM_NORMAL_LIMIT=12.
MAX_DRIFT=.003

def extended_xml(s,*,fingers=4,wrist=True,dt=.002):
    if fingers not in (4,5):raise ValueError("only reference 4 or radial 5 proof-of-concept")
    root=ET.fromstring(make_xml(s,dt,camera_images=False));palm=root.find("worldbody/body[@name='palm']")
    actuator=root.find("actuator")
    if fingers==5:
        template=copy.deepcopy(palm.find("body[@name='prox0']"))
        for i in range(4):palm.remove(palm.find(f"body[@name='prox{i}']"))
        tendon=root.find("tendon")
        for el in list(tendon):tendon.remove(el)
        actuator.remove(actuator.find("motor[@name='one_grasp_motor']"))
        for i in range(5):
            b=copy.deepcopy(template)
            for node in b.iter():
                name=node.get("name")
                if name:
                    for prefix in ("prox","dist","j","pad","root","tip"):
                        if name.startswith(prefix+"0"):node.set("name",prefix+str(i)+name[len(prefix)+1:]);break
            phi=math.pi+i*2*math.pi/5
            radius=.0507
            b.set("pos",vector((radius*math.cos(phi),radius*math.sin(phi),0.)))
            b.attrib.pop("euler",None)
            yaw=phi-math.pi
            # Rz(yaw) * Ry(0.30), radial inward-flex orientation inherited from left reference.
            c,sn=math.cos(yaw/2),math.sin(yaw/2);cy,sy=math.cos(.15),math.sin(.15)
            b.set("quat",vector((c*cy,-sn*sy,c*sy,sn*cy)))
            palm.append(b)
            t=ET.SubElement(tendon,"fixed",name=f"finger_tendon{i}")
            ET.SubElement(t,"joint",joint=f"j{i}a",coef=".008")
            ET.SubElement(t,"joint",joint=f"j{i}b",coef=".006")
            ET.SubElement(actuator,"motor",name=f"finger_motor{i}",tendon=f"finger_tendon{i}",gear="1",ctrlrange="0 18")
    if wrist:
        j=ET.Element("joint",name="wrist_yaw",type="hinge",axis="0 0 1",range=vector((-WRIST_RANGE,WRIST_RANGE)),damping=".04",armature=".003")
        palm.insert(1,j)
        ET.SubElement(actuator,"position",name="wrist_motor",joint="wrist_yaw",kp="2.5",kv=".25",
                      ctrlrange=vector((-WRIST_RANGE,WRIST_RANGE)),forcerange="-2 2")
    return ET.tostring(root,encoding="unicode")

class ExtendedPlant(Plant):
    def __init__(self,s,fingers=4,wrist=True,dt=.002):
        self.p=s;self.fingers=fingers;self.wrist=wrist;self.dt=dt
        self.model=mujoco.MjModel.from_xml_string(extended_xml(s,fingers=fingers,wrist=wrist,dt=dt))
        m=self.model;self.data=mujoco.MjData(m);d=self.data
        self.palm=int(m.body("palm").id);self.object=int(m.body("object").id)
        self.obj_geom=int(m.geom("cylinder").id);self.floor=int(m.geom("floor").id)
        self.stage_q=int(m.jnt_qposadr[m.joint("stage_z").id]);self.stage_v=int(m.jnt_dofadr[m.joint("stage_z").id])
        self.pads={int(m.geom(f"pad{i}{suffix}").id):i for i in range(fingers) for suffix in ("a","b")}
        self.joints=[int(m.jnt_qposadr[m.joint(f"j{i}{suffix}").id]) for i in range(fingers) for suffix in ("a","b")]
        self.wrist_q=int(m.jnt_qposadr[m.joint("wrist_yaw").id]) if wrist else None
        self.wrist_v=int(m.jnt_dofadr[m.joint("wrist_yaw").id]) if wrist else None
        self.wrist_ctrl=int(m.actuator("wrist_motor").id) if wrist else None
        self.finger_ctrl=np.array([int(m.actuator(f"finger_motor{i}").id) for i in range(fingers)]) if fingers==5 else np.array([int(m.actuator("one_grasp_motor").id)])
        mujoco.mj_forward(m,d)
    def contacts(self):
        n=np.zeros(self.fingers);shear=np.zeros(self.fingers);floor=0.;raw=np.zeros(6)
        for j in range(self.data.ncon):
            c=self.data.contact[j];a,b=int(c.geom1),int(c.geom2)
            other=b if a==self.obj_geom else a if b==self.obj_geom else None
            if other is None:continue
            mujoco.mj_contactForce(self.model,self.data,j,raw)
            nn=max(0.,float(raw[0]))
            if other==self.floor:floor+=nn
            elif other in self.pads:
                i=self.pads[other];n[i]+=nn;shear[i]+=np.hypot(raw[1],raw[2])
        return n,shear,floor
    def command(self,drives,stage,wrist_target):
        d=self.data;d.ctrl[0]=stage
        lengths=np.asarray(d.ten_length[:len(self.finger_ctrl)])
        tension=np.clip(1200.*(np.asarray(drives)-lengths),0,TENSION_CAP)
        d.ctrl[self.finger_ctrl]=tension*(4 if self.fingers==4 else 1)
        if self.wrist:d.ctrl[self.wrist_ctrl]=np.clip(wrist_target,-WRIST_RANGE,WRIST_RANGE)
        return tension
    def local_pose(self):
        obj,palm,clear=self.pose();R=self.data.xmat[self.palm].reshape(3,3);O=self.data.xmat[self.object].reshape(3,3).copy()
        return R.T@(obj-palm),R.T@O,O,clear

def geometry(p):
    if p.fingers==4:return plant_features(p)
    d=p.data;m=p.model;palm=d.xpos[p.palm];obj=d.xpos[p.object];axis=d.xmat[p.object].reshape(3,3)[:,2]
    pts=np.asarray([[d.xpos[m.body(f"prox{i}").id],d.xpos[m.body(f"dist{i}").id],d.site_xpos[m.site(f"tip{i}").id]] for i in range(5)])
    blocks=[]
    for view in CAMERAS:
        c=project(obj-palm,view);a=project(axis,view);extent=RADIUS*np.abs(a[:2])+p.p.radius*np.sqrt(np.maximum(0,1-a[:2]**2))
        objfeat=np.r_[1,c/POSITION_SCALE_M,a,np.r_[c[:2]-extent,c[:2]+extent]/POSITION_SCALE_M,np.array([p.p.radius,RADIUS])/SIZE_SCALE_M]
        f=np.array([project(x-palm,view)/POSITION_SCALE_M for finger in pts for x in finger]).reshape(-1)
        blocks.append(np.clip(np.r_[objfeat,f],-1,1))
    return np.asarray(blocks,dtype=np.float32).reshape(-1)

def angle_between(A,B):
    return float(np.arccos(np.clip((np.trace(A.T@B)-1)/2,-1,1)))
def yaw(R):return math.atan2(R[1,0],R[0,0])
def wrap(a):return math.atan2(math.sin(a),math.cos(a))

def trial(s,*,fingers=4,wrist=True,target_deg=30.,dt=.002,policy=None,seed=123,trace=False):
    p=ExtendedPlant(s,fingers,wrist,dt);d=p.data
    rng=np.random.default_rng(seed);ctrl_dt=DEFAULT_CONTROL_DT;sub=round(ctrl_dt/dt)
    drives=np.zeros(len(p.finger_ctrl));tension=np.zeros_like(drives);wtarget=0.
    peak=0.;step_count=0;ncon_sum=0;min_clear=np.inf;hold_ground=False;drift=0.;rot_slip=0.;rows=[]
    f_hist=deque(maxlen=4);sem_hist=deque(maxlen=2)
    lift_start=1.7;lift_end=3.4;rotation_start=3.9
    target=math.radians(target_deg if wrist else 0);duration=max(.4,1.5*abs(target)/WRIST_MAX_RATE)
    rotation_end=rotation_start+duration;end=rotation_end+.5
    start_rel=start_R=start_O=None;last_phase=""
    t0=time.perf_counter(); physics_wall=0.
    for k in range(round(end/ctrl_dt)):
        t=k*ctrl_dt;n,sh,floor=p.contacts()
        phase="close" if t<lift_start else "lift" if t<lift_end else "hold"
        goal="GRASP" if t<lift_end else "HOLD"
        raw=np.r_[n,sh,tension]
        noisy=np.clip(raw+rng.normal(0,s.force_noise,raw.shape),0,np.r_[np.full(2*fingers,12.),np.full(len(tension),18.)])
        f_norm=(noisy/np.r_[np.full(2*fingers,12.),np.full(len(tension),18.)]).astype(np.float32)
        geom=geometry(p)
        if not f_hist:
            f_hist.extend([f_norm.copy() for _ in range(4)]);sem_hist.extend([geom.copy() for _ in range(2)])
        else:f_hist.append(f_norm);sem_hist.append(geom)
        if t<.25:desired=np.zeros_like(drives)
        elif fingers==4 and policy is not None:
            o={"goal":np.eye(3,dtype=np.float32)[0 if goal=="GRASP" else 1],
               "phase":np.eye(5,dtype=np.float32)[{"close":0,"lift":1,"hold":2}[phase]],
               "proprio":np.array([min(1.,t/(5.4 if goal=="GRASP" else 2.5)),drives[0]/MAX_DRIVE,d.qpos[p.stage_q]/.095,d.qvel[p.stage_v]/.12,0],np.float32).clip(-1,1),
               "force_history":np.concatenate(f_hist),"semantics":np.concatenate(sem_hist)}
            action=policy.predict(o)[0];desired=np.clip(drives+action*MAX_DELTA,0,MAX_DRIVE)
        elif fingers==4:
            total=float(noisy[:4].sum());f_goal=4.5 if t<lift_end else 6.5
            desired=np.clip(drives+.0004*(f_goal-total),0,MAX_DRIVE)
            if t<lift_start and total<1.:desired=np.maximum(desired,.016)
            desired=np.clip(desired,drives-MAX_DELTA,drives+MAX_DELTA)
        else:
            # Individual tendon feedback, total target distributed over contacts.
            # With missing contact, a bounded close command attempts acquisition.
            target_per=(4.5 if t<lift_end else 6.5)/5
            desired=np.clip(drives+.0004*(target_per-noisy[:5]),0,MAX_DRIVE)
            if t<lift_start:desired=np.where(noisy[:5]<.15,np.maximum(desired,.014),desired)
            desired=np.clip(desired,drives-MAX_DELTA,drives+MAX_DELTA)
        old=drives.copy()
        if t>=rotation_start and start_rel is None:
            start_rel,start_R,start_O,clear=p.local_pose()
        for j in range(sub):
            now=t+(j+1)*dt
            drives=old+(desired-old)*(j+1)/sub
            stage=LIFT_GOAL*smooth((now-lift_start)/1.3)
            wtarget=target*smooth((now-rotation_start)/duration)
            q0=time.perf_counter();tension=p.command(drives,stage,wtarget);mujoco.mj_step(p.model,d);physics_wall+=time.perf_counter()-q0
            n,sh,floor=p.contacts();peak=max(peak,float(n.sum()));ncon_sum+=int(d.ncon);step_count+=1
            if not np.isfinite(d.qpos).all():raise FloatingPointError("nonfinite physics state")
            if start_rel is not None:
                loc,L,O,clear=p.local_pose();drift=max(drift,float(np.linalg.norm(loc-start_rel)))
                rot_slip=max(rot_slip,angle_between(start_R,L));min_clear=min(min_clear,clear);hold_ground|=floor>.02
        if trace:
            loc,L,O,clear=p.local_pose()
            rows.append({"time_s":round(t+ctrl_dt,5),"goal":goal,"phase":phase,"wrist_target_deg":math.degrees(wtarget),
                "wrist_deg":math.degrees(d.qpos[p.wrist_q]) if wrist else 0.,
                "object_yaw_deg":math.degrees(yaw(O)),"drives_mm":(drives*1000).tolist(),"normal_N":n.tolist(),
                "local_object_m":loc.tolist(),"clearance_m":clear,"semantic_latest":geom.tolist()})
    elapsed=time.perf_counter()-t0;loc,L,O,clear=p.local_pose()
    wrist_angle=float(d.qpos[p.wrist_q]) if wrist else 0.
    object_delta=wrap(yaw(O)-yaw(start_O)) if start_O is not None else 0.
    wrist_error=abs(wrap(wrist_angle-target))
    obj_error=abs(wrap(object_delta-target))
    success=bool(min_clear>.008 and not hold_ground and drift<MAX_DRIFT and rot_slip<math.radians(8) and peak<=SIM_NORMAL_LIMIT and wrist_error<math.radians(3) and obj_error<math.radians(5))
    return {"fingers":fingers,"wrist":wrist,"nv":int(p.model.nv),"nu":int(p.model.nu),"target_deg":math.degrees(target),
        "success":success,"min_clear_mm":1000*min_clear,"max_local_drift_mm":1000*drift,"max_local_rotation_slip_deg":math.degrees(rot_slip),
        "wrist_error_deg":math.degrees(wrist_error),"object_rotation_error_deg":math.degrees(obj_error),"object_delta_deg":math.degrees(object_delta),
        "peak_normal_N":peak,"ground_support":hold_ground,"mean_contacts":ncon_sum/step_count,"physics_steps":step_count,
        "seconds_physics":physics_wall,"seconds_wall":elapsed,"physics_steps_per_s":step_count/physics_wall,
        "control_steps_per_s":step_count/sub/elapsed,"rotation_duration_s":duration+.5,"trace":rows}

def main():
    pa=argparse.ArgumentParser(description=__doc__);pa.add_argument("--out",type=Path,required=True)
    pa.add_argument("--policy",type=Path);pa.add_argument("--cases",type=int,default=5);pa.add_argument("--angle",type=float,default=30)
    a=pa.parse_args();a.out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(1)
    policy=None
    if a.policy:
        m=TargetNet();m.load_state_dict(torch.load(a.policy,map_location="cpu",weights_only=True));m.eval();policy=HybridPolicy(m)
    rng=np.random.default_rng(55001);res=[]
    for i in range(a.cases):
        s=Scenario(friction=float(rng.uniform(.75,1.05)),mass=float(rng.uniform(.075,.125)),radius=float(rng.uniform(.029,.031)),
            offset_x=float(rng.uniform(-.001,.001)),offset_y=float(rng.uniform(-.001,.001)),force_noise=.015)
        for name,n,w,angle,learned in (("four_locked",4,False,0,False),("four_wrist_rule",4,True,a.angle,False),
                ("four_wrist_learned_grip",4,True,a.angle,True),("five_wrist_rule",5,True,a.angle,False)):
            if learned and not policy:continue
            r=trial(s,fingers=n,wrist=w,target_deg=angle,policy=policy if learned else None,seed=55001+i,trace=i==0)
            trace=r.pop("trace")
            r.update({"case":i,"variant":name,"scenario":s.json()});res.append(r)
            print(json.dumps({k:v for k,v in r.items() if k!="scenario"}),flush=True)
            if trace:
                with (a.out/f"{name}_trace.jsonl").open("w") as f:
                    for row in trace:f.write(json.dumps(row)+"\n")
    summary=[]
    for name in sorted({r["variant"] for r in res}):
        rows=[r for r in res if r["variant"]==name]
        summary.append({"variant":name,"cases":len(rows),"successes":sum(r["success"] for r in rows),
                        "nv":rows[0]["nv"],"nu":rows[0]["nu"],"median_contacts":float(np.median([r["mean_contacts"] for r in rows])),
                        "median_physics_steps_per_s":float(np.median([r["physics_steps_per_s"] for r in rows])),
                        "median_control_steps_per_s":float(np.median([r["control_steps_per_s"] for r in rows])),
                        "median_drift_mm":float(np.median([r["max_local_drift_mm"] for r in rows])),
                        "median_object_rotation_error_deg":float(np.median([r["object_rotation_error_deg"] for r in rows]))})
    json_write(a.out/"feasibility.json",{"provenance":provenance(),"policy_sha256":sha256(a.policy) if a.policy else None,
              "note":"Feasibility dev cases only; four/wrist rule and V4.1 learned grip + scripted wrist; radial five rule only. No training or hardware claim.","summary":summary,"cases":res})
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
