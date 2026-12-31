"""S0/S1: tendon axial wrist on physical XYZ/yaw piano carriage.
The W0 learned policy drives the added longitudinal roll; yaw and XYZ remain
separate position-actuated axes. Numeric C-major scale exercise, no audio.
"""
from __future__ import annotations
import argparse,math
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np,mujoco,torch
from .piano_p4 import (MovingPiano,FINGERS,augment_mobile,rot,thumb_ik,THUMB_OPPOSITION_LIMIT,
                       SPLAY_LIMIT,ik,run_groups)
from .piano import PianoKeyParams
from .wrist_antagonist import policy_model,MAX_T,PRELOAD
from .piano_thumb_t4 import load
from .piano_thumb_t6 import analyze
from .common import json_write,sha256,provenance
def augment_tendon(xml,keys,digits,opposed):
    r=ET.fromstring(augment_mobile(xml,keys,digits,opposed));world=r.find('worldbody')
    p=world.find("body[@name='moving_palm']");world.remove(p)
    carrier=ET.SubElement(world,'body',name='wrist_carriage',pos=p.get('pos'),gravcomp='1')
    ET.SubElement(carrier,'inertial',pos='0 0 0',mass='.05',diaginertia='.00015 .00015 .00015')
    for j in list(p.findall('joint')):p.remove(j);carrier.append(j)
    p.set('pos','0 0 0');carrier.append(p)
    p.insert(0,ET.Element('joint',name='axial_roll',type='hinge',axis='0 1 0',range='-.65 .65',damping='.035',armature='.0001'))
    for s,x in [('A',-.044),('B',.044)]:
        ET.SubElement(carrier,'site',name='fix_'+s,pos=f'{x} -.065 .085',size='.002',rgba='.8 .2 .2 1' if s=='A' else '.2 .35 .9 1')
        ET.SubElement(p,'site',name='move_'+s,pos=f'{-.035 if s=="A" else .035} 0 0',size='.002')
    t=r.find('tendon')
    if t is None:t=ET.SubElement(r,'tendon')
    a=r.find('actuator')
    for s in ('A','B'):
        sp=ET.SubElement(t,'spatial',name='wrist_muscle_'+s,width='.0015',rgba='.85 .2 .18 1' if s=='A' else '.15 .35 .9 1')
        ET.SubElement(sp,'site',site='fix_'+s);ET.SubElement(sp,'site',site='move_'+s)
        ET.SubElement(a,'motor',name='pull_'+s,tendon='wrist_muscle_'+s,ctrlrange='-70 0',forcerange='-70 0')
    return ET.tostring(r,encoding='unicode')
class TendonPiano(MovingPiano):
    def __init__(self,params=PianoKeyParams(),digits=FINGERS,per_key_params=None,opposed_thumb=True,*,roll_net,roll_target=0.,augment_fn=None):
        self.roll_net=roll_net;self.roll_target=roll_target;self.tension=np.full(2,PRELOAD);self.int_error=0.
        self.roll_indices_ready=False;self.roll_maxerror=0.;self.roll_min=100.;self.roll_max=0.;self.roll_tau=0.;self.roll_limit=0;self.roll_diff=0.
        super().__init__(params,digits,per_key_params,opposed_thumb,augment_fn=augment_fn or (lambda xml,keys:augment_tendon(xml,keys,digits,opposed_thumb)))
        self.roll_maxerror=0.;self.roll_min=100.;self.roll_max=0.;self.roll_tau=0.;self.roll_limit=0;self.roll_diff=0.
    def reset_hand(self):
        j=self.model.joint('axial_roll').id;self.roll_joint=j;self.roll_q=int(self.model.jnt_qposadr[j]);self.roll_v=int(self.model.jnt_dofadr[j])
        self.roll_act=[self.model.actuator('pull_'+s).id for s in ('A','B')]
        self.fixed=[self.model.site('fix_'+s).id for s in ('A','B')]
        self.moving=[self.model.site('move_'+s).id for s in ('A','B')]
        self.roll_indices_ready=True
        super().reset_hand()
    def moment(self,data=None):
        data=self.data if data is None else data
        center=data.xanchor[self.roll_joint];axis=data.xaxis[self.roll_joint];m=[]
        for a,b in zip(self.fixed,self.moving):
            v=data.site_xpos[a]-data.site_xpos[b];v/=np.linalg.norm(v)
            m.append(float(np.cross(data.site_xpos[b]-center,v)@axis))
        return np.array(m)
    def roll_observation(self):
        return float(self.data.qpos[self.roll_q]),float(self.data.qvel[self.roll_v]),self.moment(),self.tension
    def step(self,*args,**kwargs):
        if not self.roll_indices_ready:return super().step(*args,**kwargs)
        q,v,moment,tension=self.roll_observation();self.int_error=float(np.clip(self.int_error+(self.roll_target-q)*self.dt,-.2,.2))
        if round(self.data.time/self.dt)%5==0:
            obs=np.array([q/.65,v/8,self.roll_target/.65,0.,self.int_error/.2,*(moment/.035),*(tension/MAX_T)],np.float32)
            with torch.no_grad():self.roll_command=self.roll_net(torch.tensor(obs)).numpy()
        if not hasattr(self,'roll_command'):self.roll_command=np.full(2,PRELOAD/MAX_T)
        target=np.clip(self.roll_command,0,1)*MAX_T
        lag=np.where(target>self.tension,.018,.028)
        self.tension+=(target-self.tension)*(1-np.exp(-self.dt/lag));self.data.ctrl[self.roll_act]=-self.tension
        ev=super().step(*args,**kwargs)
        actual=-self.data.actuator_force[self.roll_act];torque=float(self.data.qfrc_actuator[self.roll_v])
        self.roll_maxerror=max(self.roll_maxerror,abs(float(self.data.qpos[self.roll_q])-self.roll_target))
        self.roll_min=min(self.roll_min,float(min(actual)));self.roll_max=max(self.roll_max,float(max(actual)));self.roll_tau=max(self.roll_tau,abs(torque))
        self.roll_diff=max(self.roll_diff,abs(torque-float(self.moment()@actual)));self.roll_limit+=int(abs(self.data.qpos[self.roll_q])>.6501)
        return ev
    def inverse(self,d,target,pose=None):
        if pose is None:
            root=self.data.xpos[self.roots[d]];R=self.data.xmat[self.palm_body].reshape(3,3)
        else:
            yaw=pose[3];a=self.roll_target;c,s=math.cos(a),math.sin(a)
            Rz=np.eye(3);Rz[:2,:2]=rot(yaw);R=Rz@np.array([[c,0,s],[0,1,0],[-s,0,c]])
            root=pose[:3]+R@self.root_offset(d)
        local=R.T@(np.asarray(target)-root);angle=math.atan2(-local[0],local[1]);distance=float(np.linalg.norm(local[:2]))
        if self.is_thumb(d):
            if abs(angle)>THUMB_OPPOSITION_LIMIT:raise ValueError(f"thumb opposition unreachable {angle}")
            q=thumb_ik(distance,float(local[2]),0.)
            return np.r_[angle,q[0],0.,q[1:]]
        if abs(angle)>SPLAY_LIMIT:raise ValueError(f"splay unreachable {angle}")
        return np.r_[angle,ik(distance,float(local[2]),base_y=0.,base_z=0.)]
    def roll_report(self):
        return dict(target_rad=self.roll_target,max_error_deg=math.degrees(self.roll_maxerror),min_tension_N=self.roll_min,max_tension_N=self.roll_max,max_torque_Nm=self.roll_tau,limit_samples=self.roll_limit,torque_geometry_max_discrepancy_Nm=self.roll_diff)

def run_case(p1,short,thumb,wrist,mode,params,gap=1.8,interval=.50,roll=0.,yaw=.18,trace=False):
    factory=lambda params,digits,per_key_params,opposed_thumb:TendonPiano(params,digits,per_key_params,opposed_thumb,roll_net=wrist,roll_target=roll)
    if mode.startswith('single'):
        d=int(mode[-1]);n=(60,62,64,65,67)[d];groups=[[(d,n,yaw,.12)]];patterns=[[(0.,.16,[d])]];starts=[2.2];expected=[n]
    elif mode=='three':
        groups=[[(2,64,yaw,.12)],[(0,65,-yaw,.12),(1,67,-yaw,.12)]]
        patterns=[[(0.,.16,[2])],[(0.,.16,[0]),(interval,.16,[1])]];starts=[2.2,2.2+.16+gap];expected=[64,65,67]
    else:
        groups=[[(d,n,yaw,.12) for d,n in enumerate((60,62,64))],[(d,n,-yaw,.12) for d,n in enumerate((65,67,69,71,72))]]
        patterns=[[(i*interval,.16,[i]) for i in range(3)],[(i*interval,.16,[i]) for i in range(5)]]
        starts=[2.2,2.2+2*interval+.16+gap];expected=[60,62,64,65,67,69,71,72]
    r=run_groups(groups,p1,params=params,opposed_thumb=True,thumb_net=thumb,short_net=short,adaptive_motion=True,adaptive_geometry=True,timed_phrases=patterns,global_starts=starts,fast_transition=True,overlap_transition=True,direct_transition=True,piano_factory=factory,trace=trace,trace_every=20)
    s=analyze(r);s['expected']=expected;s['observed']=[e['midi'] for e in r['events'] if e['type']=='key_on']
    s['roll']=r['plant_roll'];s['rhythm_gate']=bool(s['rhythm_gate'] and s['observed']==expected and r['plant_roll']['limit_samples']==0 and r['plant_roll']['max_error_deg']<=6 and r['plant_roll']['min_tension_N']>=0 and r['plant_roll']['max_tension_N']<=70.00001)
    r.pop('thumb_examples');return dict(mode=mode,summary=s,case=r,params=params.__dict__,requested_start_times=starts)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','wrist','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--modes',nargs='+',required=True);p.add_argument('--seed',type=int,required=True)
    p.add_argument('--count',type=int,default=1);p.add_argument('--gap',type=float,default=1.8);p.add_argument('--interval',type=float,default=.5);p.add_argument('--roll',type=float,default=0.);a=p.parse_args()
    torch.set_num_threads(1);nets=[load(getattr(a,n)) for n in ('p1','short','thumb')]
    wrist=policy_model();wrist.load_state_dict(torch.load(a.wrist,weights_only=True,map_location='cpu'));wrist.eval()
    rng=np.random.default_rng(a.seed);rows=[]
    for mode in a.modes:
        for i in range(a.count):
            params=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)))
            yaw=float(rng.choice([-1,1])*rng.uniform(.16,.21))
            row=run_case(*nets,wrist,mode,params,a.gap,a.interval,a.roll,yaw,trace=(i==0));rows.append(row)
            print(mode,i,row['summary']['rhythm_gate'],row['case']['failure'],'roll',row['summary']['roll']['max_error_deg'],flush=True)
        json_write(a.out,dict(source=provenance(),seed=a.seed,rows=rows,policy_hashes={n:sha256(getattr(a,n)) for n in ('p1','short','thumb','wrist')}))
if __name__=='__main__':main()
