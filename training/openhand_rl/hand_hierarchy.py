"""Layered 22-DOF free-space hand: 21 finger joints + tendon-driven axial wrist.

High level supplies whole-hand joint goals; middle level screens joint-space
paths and time-parameterizes synchronized motion; the low level combines
the isolated learned W0 tendon controller with existing finger position servos.
No piano, palm translation, or imported music.
"""
from __future__ import annotations
import argparse,math
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np,mujoco,torch
from .wrist_antagonist import Wrist,model_xml,policy_model,MAX_T,PRELOAD,DT,CONTROL
from .piano_p4 import augment_mobile
from .common import json_write,sha256,provenance

DEV=20270175;TEST=20270176
NEUTRAL=np.array([0., .40,-.12,0.,.22,.15, .11,-.12,.20,.12, .02,-.12,.20,.12, -.08,-.12,.20,.12, -.17,-.12,.20,.12])

def hand_model_xml(inertia=.0007,damping=.035):
    base=ET.fromstring(model_xml(inertia,damping))
    hand=ET.fromstring(augment_mobile('<mujoco><worldbody/></mujoco>',[],opposed_thumb=True))
    palm=hand.find("worldbody/body[@name='moving_palm']")
    for j in list(palm.findall('joint')):palm.remove(j)
    # Original hand points along +Y. Mount on proximal axial wrist (+Z here).
    palm.set('pos','0 0 .05');palm.set('quat','.7071067811865476 .7071067811865476 0 0')
    wrist=base.find("worldbody/body[@name='wrist']")
    dummy=wrist.find("geom[@name='palm_load']");wrist.remove(dummy)
    rotor=wrist.find("geom[@name='rotor']");rotor.set('contype','0');rotor.set('conaffinity','0')
    ET.SubElement(wrist,'geom',name='palm_mount',type='cylinder',pos='0 0 .012',size='.014 .008',rgba='.52 .58 .64 1',mass='.01',contype='0',conaffinity='0')
    wrist.append(palm)
    act=base.find('actuator')
    for x in hand.find('actuator'):
        if not x.get('name','').startswith('palm_'):act.append(x)
    return ET.tostring(base,encoding='unicode')

class FullHand(Wrist):
    def __init__(self,job):
        self.model=mujoco.MjModel.from_xml_string(hand_model_xml(job['inertia'],job['damping']))
        self.data=mujoco.MjData(self.model);self.data.qpos[:]=NEUTRAL
        # Joint declaration order is not actuator declaration order (thumb
        # flex and roll differ). Route by the actual transmission ID.
        self.finger_actuators=[]
        for jid in range(1,self.model.njnt):
            j=self.model.joint(jid)
            aid=self.model.actuator(j.name.replace('_hinge','_servo')).id
            assert int(self.model.actuator_trnid[aid,0])==jid
            assert int(self.model.jnt_qposadr[jid])==jid
            self.finger_actuators.append(aid)
        self.data.ctrl[self.finger_actuators]=NEUTRAL[1:]
        self.fixed=[self.model.site('fix_'+s).id for s in ('A','B')]
        self.moving=[self.model.site('move_'+s).id for s in ('A','B')]
        self.body=self.model.body('wrist').id;self.tension=np.full(2,PRELOAD)
        self.int_error=0.;self.tau_on=job['tau_on'];self.tau_off=job['tau_off']
        self.probe=mujoco.MjData(self.model)
        self.finger_geoms={g:int(self.model.geom(g).name.split('_')[1]) for g in range(self.model.ngeom) if self.model.geom(g).name.startswith('finger_')}
        assert self.model.nq==22 and self.model.nu==23
        mujoco.mj_forward(self.model,self.data)
    def step(self,command,disturbance=0.):
        target=np.clip(command,0.,1.)*MAX_T
        tau=np.where(target>self.tension,self.tau_on,self.tau_off)
        self.tension+=(target-self.tension)*(1-np.exp(-DT/tau))
        self.data.ctrl[:2]=-self.tension;self.data.qfrc_applied[0]=disturbance
        mujoco.mj_step(self.model,self.data)
        return -self.data.actuator_force[:2].copy(),float(self.data.qfrc_actuator[0]),self.moment()
    def inter(self,data,force=False):
        result=0;v=np.zeros(6)
        for i,c in enumerate(data.contact):
            x=self.finger_geoms.get(int(c.geom1));y=self.finger_geoms.get(int(c.geom2))
            if x is None or y is None or x==y:continue
            if force:
                mujoco.mj_contactForce(self.model,data,i,v)
                if v[0]>1e-5:result+=1
            elif c.dist<-.0001:result+=1
        return result
    def feasible(self,start,goal):
        if any(goal<self.model.jnt_range[:,0]) or any(goal>self.model.jnt_range[:,1]):return False
        for u in np.linspace(0.,1.,17):
            self.probe.qpos[:]=start+(goal-start)*u;mujoco.mj_forward(self.model,self.probe)
            if self.inter(self.probe):return False
        return True

def fixture(seed,count):
    rng=np.random.default_rng(seed);rows=[]
    for i in range(count):
        rows.append(dict(index=i,seed=int(rng.integers(2**31-1)),inertia=float(rng.uniform(.0005,.0011)),
            damping=float(rng.uniform(.025,.045)),tau_on=float(rng.uniform(.014,.024)),tau_off=float(rng.uniform(.022,.034)),
            disturbance=float(rng.choice([-1,1])*rng.uniform(.03,.07))))
    return rows

def random_goal(rng,i):
    q=NEUTRAL.copy();q[0]=float((1 if i%2==0 else -1)*rng.uniform(.25,.54))
    q[1:6]=[rng.uniform(.26,.55),rng.uniform(-.20,.38),rng.uniform(-.23,.23),rng.uniform(.12,.60),rng.uniform(.10,.45)]
    for d in range(1,5):
        a=6+4*(d-1);q[a:a+4]=[NEUTRAL[a]+rng.uniform(-.09,.09),rng.uniform(-.15,.55),rng.uniform(.12,1.),rng.uniform(.08,.65)]
    return q

def plan(hand,job,axis=None):
    rng=np.random.default_rng(job['seed']);targets=[];rejected=0;start=NEUTRAL.copy()
    if axis is not None:
        for sign in (1,-1):
            goal=NEUTRAL.copy();goal[axis]+=sign*.23
            if hand.feasible(start,goal):return [goal,NEUTRAL.copy()],rejected
            rejected+=1
        raise ValueError('axis sweep infeasible')
    for i in range(3):
        for _ in range(60):
            goal=random_goal(rng,i)
            if hand.feasible(start,goal):
                targets.append(goal);start=goal;break
            rejected+=1
        else:raise ValueError('could not screen a collision-free candidate')
    return targets,rejected

def execute(job,net,axis=None,record=False,trace=False):
    h=FullHand(job);targets,rejected=plan(h,job,axis)
    old=NEUTRAL.copy();errors=[];final=[];trace_rows=[];examples=[];inter=0;limits=0
    max_t=0.;min_t=MAX_T;max_tau=0.;sat=0;max_mismatch=0.
    observed_min=h.data.qpos.copy();observed_max=h.data.qpos.copy()
    move=.60;dwell=.42;steps=round((move+dwell)/DT);u=np.full(2,PRELOAD/MAX_T)
    for j,goal in enumerate(targets):
        for i in range(steps):
            t=i*DT;s=min(t/move,1.);blend=10*s**3-15*s**4+6*s**5
            vel=(30*s*s-60*s**3+30*s**4)/move if s<1 else 0.
            target=old+(goal-old)*blend;desired_v=(goal[0]-old[0])*vel
            h.int_error=float(np.clip(h.int_error+(target[0]-h.data.qpos[0])*DT,-.2,.2))
            if i%5==0:
                obs=h.obs(target[0],desired_v)
                if net is None:u=h.teacher(target[0],desired_v)
                else:
                    with torch.no_grad():u=net(torch.tensor(obs)).numpy()
                if record:examples.append((obs,u.copy()))
                # Mid-level assigns independent 21 finger goals. Existing
                # physical low-level joint servos track them at 5 ms cadence.
                h.data.ctrl[h.finger_actuators]=target[1:]
            disturbance=job['disturbance'] if move+.05<=t<move+.17 and axis is None else 0.
            tension,tau,m=h.step(u,disturbance)
            max_t=max(max_t,float(max(tension)));min_t=min(min_t,float(min(tension)));max_tau=max(max_tau,abs(tau))
            max_mismatch=max(max_mismatch,abs(tau-float(m@tension)))
            inter+=h.inter(h.data,force=True)
            q=h.data.qpos.copy();observed_min=np.minimum(observed_min,q);observed_max=np.maximum(observed_max,q)
            limits+=int(any(q<h.model.jnt_range[:,0]-.005) or any(q>h.model.jnt_range[:,1]+.005))
            errors.append(np.degrees(abs(q-target)))
            if t>=move+dwell-.10:final.append(np.degrees(abs(q-goal)))
            if trace and i%10==0:trace_rows.append(dict(t=float(h.data.time),q=q.tolist(),goal=target.tolist(),tension=tension.tolist(),torque=tau))
        old=goal
    e=np.array(errors);f=np.array(final);p95=np.percentile(e,95,axis=0);hold=np.max(f,axis=0);span=observed_max-observed_min
    ok=bool(p95[0]<=5 and hold[0]<=2.5 and max(p95[1:])<=5 and max(hold[1:])<=3 and inter==0 and limits==0 and min_t>=0 and max_t<=MAX_T+1e-6 and max_tau<=2.2)
    if axis is not None:ok=bool(ok and span[axis]>=.14)
    return dict(success=ok,axis=axis,job=job,rejected=rejected,targets=[t.tolist() for t in targets],
        wrist_p95_deg=float(p95[0]),finger_max_p95_deg=float(max(p95[1:])),wrist_hold_deg=float(hold[0]),finger_max_hold_deg=float(max(hold[1:])),
        max_tension_N=max_t,min_tension_N=min_t,max_torque_Nm=max_tau,max_torque_geometry_discrepancy_Nm=max_mismatch,
        inter_contact_samples=inter,limit_samples=limits,span_rad=span.tolist(),trace=trace_rows,examples=examples)
def summary(rows):
    return dict(cases=len(rows),successes=sum(r['success'] for r in rows),rejected_candidates=sum(r['rejected'] for r in rows),
        max_wrist_p95_deg=max(r['wrist_p95_deg'] for r in rows),max_finger_p95_deg=max(r['finger_max_p95_deg'] for r in rows),
        max_wrist_hold_deg=max(r['wrist_hold_deg'] for r in rows),max_finger_hold_deg=max(r['finger_max_hold_deg'] for r in rows),
        max_tension_N=max(r['max_tension_N'] for r in rows),min_tension_N=min(r['min_tension_N'] for r in rows),
        max_torque_Nm=max(r['max_torque_Nm'] for r in rows),inter_contact_samples=sum(r['inter_contact_samples'] for r in rows),
        limit_samples=sum(r['limit_samples'] for r in rows),axis_span_deg=np.degrees(np.max([r['span_rad'] for r in rows],axis=0)).tolist())
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--policy',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--seed',type=int,required=True);ap.add_argument('--count',type=int,required=True);ap.add_argument('--axes',action='store_true');a=ap.parse_args()
    torch.set_num_threads(1);net=policy_model();net.load_state_dict(torch.load(a.policy,map_location='cpu',weights_only=True));net.eval()
    jobs=fixture(a.seed,a.count);rows=[]
    for i,job in enumerate(jobs):
        rows.append(execute(job,net,axis=i if a.axes else None,trace=i==0))
        if (i+1)%10==0:print(i+1,'/',len(jobs),flush=True)
    s=summary(rows);json_write(a.out,dict(source=provenance(),seed=a.seed,summary=s,policy_sha256=sha256(a.policy),
        cases=[{k:v for k,v in r.items() if k!='examples'} for r in rows]))
    print(s,flush=True)
if __name__=='__main__':main()
