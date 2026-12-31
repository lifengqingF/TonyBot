"""Isolated one-axis agonist/antagonist tendon wrist, no piano or digits.

Axis is along the model's forearm (local Z); two spatial cables terminate on
opposite radial attachments. Motors pull the cables only; no direct rotary
actuator or hidden qpos updates during an episode. Simplified muscle activation
lag, not a complete anatomical or hardware muscle model.
"""
from __future__ import annotations
import argparse, math
from pathlib import Path
import numpy as np
import mujoco,torch
from torch import nn
from .common import json_write,sha256,provenance

DT=.001; CONTROL=.005;MAX_T=70.;PRELOAD=3.
TRAIN=20270160;DEV=20270161;TEST=20270162
def model_xml(inertia=.0007,damping=.035):
    return f"""<mujoco model="isolated_antagonist_wrist">
    <compiler angle="radian"/><option timestep="{DT}" gravity="0 0 0" integrator="implicitfast"/>
    <visual><global offwidth="960" offheight="540"/></visual>
    <worldbody>
      <light pos="0 -.1 .4" diffuse=".9 .9 .9"/>
      <geom name="forearm" type="capsule" fromto="0 0 -.16 0 0 -.025" size=".018" rgba=".45 .48 .54 1" contype="0" conaffinity="0"/>
      <geom name="anchor_mount" type="box" pos="0 -.08 -.065" size=".052 .009 .008" rgba=".35 .38 .44 1" contype="0" conaffinity="0"/>
      <site name="fix_A" pos="-.044 -.085 -.065" size=".004" rgba=".8 .2 .2 1"/>
      <site name="fix_B" pos=".044 -.085 -.065" size=".004" rgba=".2 .35 .9 1"/>
      <body name="wrist" pos="0 0 0">
        <inertial pos="0 0 0" mass=".20" diaginertia=".00065 .00065 {inertia}"/>
        <joint name="axial_rotation" type="hinge" axis="0 0 1" range="-.65 .65" damping="{damping}" armature=".0001"/>
        <geom name="rotor" type="cylinder" size=".041 .008" rgba=".64 .67 .72 1"/>
        <geom name="palm_load" type="box" pos="0 .039 .012" size=".045 .032 .009" rgba=".53 .60 .72 1"/>
        <site name="move_A" pos="-.035 0 0" size=".004" rgba=".8 .2 .2 1"/>
        <site name="move_B" pos=".035 0 0" size=".004" rgba=".2 .35 .9 1"/>
      </body>
    </worldbody>
    <tendon>
      <spatial name="muscle_A" width=".002" rgba=".85 .2 .18 1"><site site="fix_A"/><site site="move_A"/></spatial>
      <spatial name="muscle_B" width=".002" rgba=".15 .35 .9 1"><site site="fix_B"/><site site="move_B"/></spatial>
    </tendon>
    <actuator>
      <motor name="pull_A" tendon="muscle_A" ctrlrange="-{MAX_T} 0" forcerange="-{MAX_T} 0"/>
      <motor name="pull_B" tendon="muscle_B" ctrlrange="-{MAX_T} 0" forcerange="-{MAX_T} 0"/>
    </actuator>
    </mujoco>"""

class Wrist:
    def __init__(self,inertia=.0007,damping=.035,initial=0.,tau_on=.018,tau_off=.028):
        self.model=mujoco.MjModel.from_xml_string(model_xml(inertia,damping));self.data=mujoco.MjData(self.model)
        self.data.qpos[0]=initial;mujoco.mj_forward(self.model,self.data)
        self.fixed=[self.model.site('fix_'+s).id for s in ('A','B')]
        self.moving=[self.model.site('move_'+s).id for s in ('A','B')]
        self.body=self.model.body('wrist').id;self.tension=np.full(2,PRELOAD);self.int_error=0.
        self.tau_on=tau_on;self.tau_off=tau_off
    def moment(self):
        center=self.data.xpos[self.body]
        out=[]
        for a,b in zip(self.fixed,self.moving):
            r=self.data.site_xpos[b]-center;v=self.data.site_xpos[a]-self.data.site_xpos[b]
            v/=np.linalg.norm(v);out.append(np.cross(r,v)[2])
        return np.array(out)
    def obs(self,target,velocity):
        q=float(self.data.qpos[0]);v=float(self.data.qvel[0])
        return np.array([q/.65,v/8.,target/.65,velocity/8.,self.int_error/.2,* (self.moment()/.035),*(self.tension/MAX_T)],np.float32)
    def teacher(self,target,velocity):
        q=float(self.data.qpos[0]);v=float(self.data.qvel[0])
        # Requested torque mapped to tensile forces using actual geometric
        # moment arms. Both muscles remain preloaded; neither pushes.
        tau=float(np.clip(2.2*(target-q)+.08*(velocity-v)+1.5*self.int_error+.035*velocity,-1.65,1.65))
        m=self.moment();t=np.full(2,PRELOAD);res=tau-float(m@t)
        k=int(np.argmax(m) if res>=0 else np.argmin(m))
        t[k]+=res/m[k]
        return np.clip(t/MAX_T,PRELOAD/MAX_T,1.)
    def step(self,command,disturbance=0.):
        target=np.clip(command,0.,1.)*MAX_T
        time_constant=np.where(target>self.tension,self.tau_on,self.tau_off)
        self.tension+=(target-self.tension)*(1-np.exp(-DT/time_constant))
        self.data.ctrl[:]=-self.tension
        self.data.qfrc_applied[0]=disturbance
        mujoco.mj_step(self.model,self.data)
        actual=-self.data.actuator_force.copy()
        return actual,float(self.data.qfrc_actuator[0]),self.moment()

def policy_model():
    return nn.Sequential(nn.Linear(9,48),nn.Tanh(),nn.Linear(48,48),nn.Tanh(),nn.Linear(48,2),nn.Sigmoid())

def fixture(seed,count):
    rng=np.random.default_rng(seed)
    out=[]
    for i in range(count):
        sign=1 if i%2==0 else -1
        targets=[float(sign*rng.uniform(.30,.57)),float(-sign*rng.uniform(.30,.57)),float(rng.uniform(-.20,.20))]
        out.append(dict(initial=float(rng.uniform(-.13,.13)),inertia=float(rng.uniform(.0005,.0011)),
            damping=float(rng.uniform(.025,.045)),tau_on=float(rng.uniform(.014,.024)),tau_off=float(rng.uniform(.022,.034)),
            targets=targets,disturbances=[float(rng.choice([-1,1])*rng.uniform(.035,.085)) for _ in targets]))
    return out

def execute(job,net=None,record=False,trace=False):
    w=Wrist(**{k:job[k] for k in ('initial','inertia','damping','tau_on','tau_off')})
    errors=[];holds=[];examples=[];records=[];cross=[];max_t=0.;min_t=MAX_T;peak_tau=0.;signs=set();limits=0;max_mismatch=0.
    start=job['initial'];cmd=np.full(2,PRELOAD/MAX_T)
    move=.48;dwell=.42;steps=round((move+dwell)/DT)
    for index,goal in enumerate(job['targets']):
        for i in range(steps):
            t=i*DT;u=min(t/move,1.)
            h=10*u**3-15*u**4+6*u**5
            hd=(30*u*u-60*u**3+30*u**4)/move if u<1 else 0.
            target=start+(goal-start)*h;velocity=(goal-start)*hd
            w.int_error=float(np.clip(w.int_error+(target-w.data.qpos[0])*DT,-.2,.2))
            if i%5==0:
                obs=w.obs(target,velocity)
                if net is None:cmd=w.teacher(target,velocity)
                else:
                    with torch.no_grad():cmd=net(torch.tensor(obs)).numpy()
                if record:examples.append((obs,cmd.copy()))
            disturbance=job['disturbances'][index] if move+.05<=t<move+.17 else 0.
            actual,tau,m=w.step(cmd,disturbance)
            max_t=max(max_t,float(max(actual)));min_t=min(min_t,float(min(actual)));peak_tau=max(peak_tau,abs(tau))
            max_mismatch=max(max_mismatch,abs(tau-float(m@actual)))
            if tau>.025:signs.add(1)
            if tau<-.025:signs.add(-1)
            q=float(w.data.qpos[0]);err=math.degrees(q-target);errors.append(err)
            limits+=int(abs(q)>.6501)
            if t>=move+dwell-.10:holds.append(abs(math.degrees(q-goal)))
            if trace and i%5==0:records.append(dict(t=float(w.data.time),q=q,target=float(target),velocity=float(w.data.qvel[0]),
                tension_N=actual.tolist(),torque_Nm=tau,disturbance_Nm=disturbance,moment_arms_m=m.tolist()))
        cross.append(float(w.data.qpos[0]));start=goal
    p95=float(np.percentile(np.abs(errors),95));hold=float(max(holds));settled=max(abs(math.degrees(q-g)) for q,g in zip(cross,job['targets']))
    success=bool(p95<=4. and hold<=2. and settled<=2. and limits==0 and min_t>=0. and max_t<=MAX_T+1e-6 and signs=={-1,1} and peak_tau<=2.2)
    return dict(success=success,p95_tracking_deg=p95,max_tracking_deg=float(max(np.abs(errors))),max_final_hold_deg=hold,
        max_final_error_deg=settled,min_tension_N=min_t,max_tension_N=max_t,max_torque_Nm=peak_tau,torque_signs=sorted(signs),
        end_angles_rad=cross,limit_samples=limits,torque_geometry_max_discrepancy_Nm=max_mismatch,
        examples=examples,trace=records,job=job)

def summarize(rows):
    return dict(cases=len(rows),successes=sum(r['success'] for r in rows),max_p95_tracking_deg=max(r['p95_tracking_deg'] for r in rows),
        max_hold_deg=max(r['max_final_hold_deg'] for r in rows),max_final_error_deg=max(r['max_final_error_deg'] for r in rows),
        min_tension_N=min(r['min_tension_N'] for r in rows),max_tension_N=max(r['max_tension_N'] for r in rows),
        max_torque_Nm=max(r['max_torque_Nm'] for r in rows),limit_samples=sum(r['limit_samples'] for r in rows),
        max_torque_geometry_discrepancy_Nm=max(r['torque_geometry_max_discrepancy_Nm'] for r in rows))
def save_rows(path,rows,extra):
    json_write(path,dict(source=provenance(),summary=summarize(rows),cases=[{k:v for k,v in r.items() if k!='examples'} for r in rows],**extra))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--mode',choices=['teacher-dev','train','dev','test'],required=True);p.add_argument('--count',type=int,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1);torch.manual_seed(TRAIN)
    if a.mode=='teacher-dev':
        rows=[execute(j,trace=i==0) for i,j in enumerate(fixture(DEV,a.count))]
        save_rows(a.out/'teacher_dev.json',rows,dict(seed=DEV,controller='analytic teacher'));print(summarize(rows),flush=True);return
    if a.mode=='train':
        rows=[execute(j,record=True) for j in fixture(TRAIN,a.count)]
        examples=[e for r in rows if r['success'] for e in r['examples']]
        assert len(examples)>1000
        x=torch.tensor(np.array([e[0] for e in examples]));y=torch.tensor(np.array([e[1] for e in examples]),dtype=torch.float32)
        net=policy_model();opt=torch.optim.AdamW(net.parameters(),lr=.002);losses=[]
        for ep in range(75):
            for ix in torch.randperm(len(x)).split(512):
                loss=nn.functional.mse_loss(net(x[ix]),y[ix]);opt.zero_grad();loss.backward();opt.step()
            with torch.no_grad():losses.append(float(nn.functional.mse_loss(net(x),y)))
        torch.save(net.state_dict(),a.out/'wrist_policy.pt')
        np.savez_compressed(a.out/'wrist_demos.npz',obs=x.numpy(),tension_commands=y.numpy())
        save_rows(a.out/'teacher_train.json',rows,dict(seed=TRAIN,examples=len(examples),losses=losses,policy_sha256=sha256(a.out/'wrist_policy.pt')))
        print('teacher',summarize(rows),'examples',len(examples),'loss',losses[0],losses[-1],flush=True);return
    net=policy_model();net.load_state_dict(torch.load(a.out/'wrist_policy.pt',map_location='cpu',weights_only=True));net.eval()
    seed=DEV if a.mode=='dev' else TEST;rows=[execute(j,net,trace=i==0) for i,j in enumerate(fixture(seed,a.count))]
    save_rows(a.out/(a.mode+'.json'),rows,dict(seed=seed,policy_sha256=sha256(a.out/'wrist_policy.pt'),controller='learned tension command'));print(summarize(rows),flush=True)
if __name__=='__main__':main()
