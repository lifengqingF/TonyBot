"""S2 physical thumb passage and recovery: E4(3)->F4(1)->G4(2).

Use actual lateral carriage and learned tendon roll control. Search a raised
middle-finger intermediate posture with thumb reaching F; screen joint/palm
paths on independent MjData. Actual physics performs passage; no qpos writes
after initialization. No audio.
"""
from __future__ import annotations
import argparse,math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np,mujoco,torch
from .piano_tendon_scale import TendonPiano
from .wrist_antagonist import policy_model
from .piano_p4 import ORIGIN,FINGERS,feasible_group_pose
from .piano import PianoKeyParams
from .piano_thumb_t4 import load
from .piano_acceptance import Cue,match_events,CONTACT_CAP_N
from .common import json_write,sha256,provenance

def safe(p,data):
    for c in data.contact:
        a,b=int(c.geom1),int(c.geom2)
        if c.dist<-.00005 and ((a in p.owner and b in p.owner and p.owner[a]!=p.owner[b]) or (a in p.key_geoms and b in p.owner) or (b in p.key_geoms and a in p.owner)):return False
    return True

def smooth(u):
    u=float(np.clip(u,0,1));return u*u*(3.-2.*u)

class Bridge:
    def __init__(self,p1,short,thumb,roll,params,seed,initial_yaw=.18,plant_factory=None,initial_assign=None,initial_reaches=None):
        self.p=TendonPiano(params,roll_net=roll) if plant_factory is None else plant_factory(params,roll);self.p1=p1;self.short=short;self.thumb=thumb;self.rng=np.random.default_rng(seed)
        self.assign={0:60,1:62,2:64} if initial_assign is None else dict(initial_assign);self.trace=[];self.cues=[];self.beats=[];self.cross=[];self.moves=[];self.phase='setup'
        self.peak=0.;self.wrong=self.nonpad=self.inter=self.breach=0;self.failed=None;self.pos={};self.collisions=[];self.contact_faults=[];self.index_splay=0.;self.index_lift=-.50;self.cross_phase=0.;self.cross_dx=0.;self.cross_dyaw=0.;self.cross_arch=.018;self.release_x=0.;self.release_z=0.;self.early_start=.025;self.early_duration=.12;self.release_boost=0.;self.palm_ff=0.;self.palm_ff_cap=.008;self.palm_ff_damp=0.;self.recovery_arch=.018;self.cross_search=0;self.release_extra=0.;self.note_leads={};self.recovery_thumb_lift=0.;self.thumb_hover=0.;self.group_hover=0.;self.transition_pitch=0.;self.stage_lift_mm=0.;self.coord=None;self.coord_trace=[];self.coord_last=None;self.transition_goal=None
        p=self.p
        g=[(d,n,initial_yaw,.12) for d,n in self.assign.items()]
        pose,reach=feasible_group_pose(p,g,False,reach_options=initial_reaches)
        p.reset(settle_s=0.);p.data.qpos[p.pq]=pose-ORIGIN;p.data.ctrl[p.pa]=pose-ORIGIN;p.data.qpos[p.roll_q]=0.
        for d in FINGERS:
            q=p.park_pose(d)
            if initial_assign is not None and d not in self.assign:q[0]=-initial_yaw
            if d in self.assign:
                rest=p.target(self.assign[d])+[0,0,.004];q=p.inverse(d,rest,pose);self.pos[d]=rest[2]
            p.data.qpos[p.fq[d]]=q;p.data.ctrl[p.fa[d]]=q
        mujoco.mj_forward(p.model,p.data)
        for _ in range(180):p.step()
        p.data.time=0.;p.events.clear()
        self.start_pose=pose;self.start_reach=reach
        if hasattr(p,"start_realism"):p.start_realism()
    def step(self):
        p=self.p;ev=p.step();f=max(p._contact.values());self.peak=max(self.peak,f);self.breach+=int(f>CONTACT_CAP_N)
        w,b,c,_=p.contacts(self.assign);self.wrong+=w;self.nonpad+=b;self.inter+=c
        if w or b or f>CONTACT_CAP_N:
            fvec=np.zeros(6)
            for j,contact in enumerate(p.data.contact):
                a,bg=int(contact.geom1),int(contact.geom2)
                key=p.key_geoms.get(a,p.key_geoms.get(bg))
                if key is None:continue
                mujoco.mj_contactForce(p.model,p.data,j,fvec)
                if fvec[0]<=1e-5:continue
                digit=p.owner.get(a,p.owner.get(bg))
                if self.assign.get(digit)!=key or fvec[0]>CONTACT_CAP_N or digit is None or p.pad[digit] not in (a,bg):
                    self.contact_faults.append(dict(t=float(p.data.time),phase=self.phase,midi=key,digit=digit,assigned=self.assign.get(digit),force=float(fvec[0]),geoms=[p.model.geom(a).name,p.model.geom(bg).name]))
        if c:
            fvec=np.zeros(6)
            for j,contact in enumerate(p.data.contact):
                a,b=int(contact.geom1),int(contact.geom2)
                if a not in p.owner or b not in p.owner or p.owner[a]==p.owner[b]:continue
                mujoco.mj_contactForce(p.model,p.data,j,fvec)
                if fvec[0]>1e-5:
                    self.collisions.append(dict(t=float(p.data.time),phase=self.phase,digits=[p.owner[a],p.owner[b]],geoms=[p.model.geom(a).name,p.model.geom(b).name],force=float(fvec[0]),distance=float(contact.dist)))
        tip0=p.data.site_xpos[p.tip[0]];tip2=p.data.site_xpos[p.tip[2]]
        if self.phase=='cross':
            self.cross.append((float(p.data.time),float(tip0[0]-tip2[0]),float(tip2[2]-tip0[2]),float(tip0[1]-tip2[1])))
        if round(p.data.time/p.dt)%20==0 or ev:
            self.trace.append(dict(t=float(p.data.time),phase=self.phase,palm=p.palm_pose().tolist(),roll=float(p.data.qpos[p.roll_q]),
                digits=[dict(id=d,q=p.data.qpos[p.fq[d]].tolist(),tip=p.data.site_xpos[p.tip[d]].tolist()) for d in FINGERS],
                events=ev,contacts=[dict(key=n,force=p._contact[n],depth=p.depth_m(n)) for n in p.notes if p._contact[n]>.001]))
    def control(self,active):
        p=self.p;ds=list(self.assign);obs=[];targets={};rest={};low={}
        if hasattr(p,"set_active_control"):p.set_active_control(active,self.assign.get(active))
        measured_force={};measured_depth={};measured_velocity={};measured_tip={}
        for d in ds:
            n=self.assign[d];targets[d]=p.target(n);rest[d]=targets[d][2]+.004+.001*self.group_hover+(.001*(self.recovery_thumb_lift+self.thumb_hover) if d==0 else 0.)+(.001*getattr(self,"recovery_pinky_hover",0.) if d==4 else 0.)
            low[d]=targets[d][2]-p.contact_depth(n,targets[d][1])*(1.065 if d!=0 else 1.)
            if hasattr(p,"depth_compensation"):low[d]-=p.depth_compensation(d)
            if hasattr(p,'measure'):
                q,v,tip,depth,velocity,force=p.measure(d,n)
            else:
                q,v,tip,depth,velocity,force=p.data.qpos[p.flex_q[d]],p.data.qvel[p.flex_v[d]],p.data.site_xpos[p.tip[d]][2],p.depth_m(n),p.velocity_m_s(n),p._contact[n]
            measured_force[d]=force;measured_depth[d]=depth;measured_velocity[d]=velocity;measured_tip[d]=tip
            obs.append([float(d==active),.12/.2,(self.pos[d]-low[d])/.014,(rest[d]-self.pos[d])/.014,(tip-rest[d])/.014,
                *q,*(v/10),depth/.01,velocity/.25,force/4])
        with torch.no_grad():
            x=torch.tensor(obs,dtype=torch.float32);actions=self.short(x).flatten().numpy()
            for i,d in enumerate(ds):
                if d==0:actions[i]=float(self.thumb(x[i]).item())
        for d,a in zip(ds,actions):
            lim=.12*5 if d==active else .8;delta=float(np.clip(a,-lim,.8))*.001
            if d==active and measured_force[d]>3:delta=max(delta,.0003)
            if d==active and d==0 and getattr(p,'thumb_guard',False):
                # Slow the last part of the downward command based solely on
                # delivered key depth, closure velocity and contact load.
                depth=measured_depth[d];speed=measured_velocity[d];load=measured_force[d]
                if (self.assign[d]==65 and getattr(p,'approach_guard',False)
                    and measured_tip[d]<targets[d][2]+.002 and depth<.005):
                    delta=max(delta,-.00035)
                if depth>.0055 and speed>.035:delta=max(delta,-.00025)
                if depth>.0075 and load>2.2:delta=max(delta,0.)
                if load>2.8:delta=max(delta,.00018)
            self.pos[d]=float(np.clip(self.pos[d]+delta,low[d],rest[d]));point=targets[d].copy();point[2]=self.pos[d];p.set_digit(d,p.inverse(d,point))
    def guarded_index(self,base):
        """Nominal CAD predictive clearance adjustment for parked index.
        Operates on estimated delivered encoders and a private kinematic
        probe; actual interdigit contact is evaluator-only.
        """
        p=self.p
        if not getattr(p,'clearance_guard',False):return
        if not hasattr(self,'_guard_probe'):
            self._guard_probe=mujoco.MjData(p.model)
            # Include every index geometry versus *all* other finger
            # geometry, not just the two interfaces seen in prior failures.
            # A local correction must not simply trade one collision for another.
            self._guard_pairs=[(a,b) for a,owner_a in p.owner.items() for b,owner_b in p.owner.items()
                               if owner_a==1 and owner_b!=1]
            self._guard_offset=0.
        probe=self._guard_probe;ix=p.fq[1][0]
        # Relative hand geometry: forecast flex/splay and pitch from delivered
        # velocities, not actual world contacts, over one short interval.
        forecast=p.data.qpos.copy()
        for d in FINGERS:forecast[p.fq[d]]+=.012*p.data.qvel[p.fv[d]]
        if hasattr(p,'pitch_q'):forecast[p.pitch_q]+=.012*p.data.qvel[p.pitch_v]
        base=np.array(base,float);limits=p.model.actuator_ctrlrange[p.fa[1][0]]
        def clearance(offset):
            probe.qpos[:]=forecast
            command=np.clip(base[0]+offset,*limits)
            probe.qpos[ix]=np.clip(forecast[ix]+.5*(command-forecast[ix]),*limits)
            mujoco.mj_kinematics(p.model,probe)
            return min(float(mujoco.mj_geomDistance(p.model,probe,a,b,.1,None)) for a,b in self._guard_pairs)
        current=clearance(self._guard_offset)
        neutral=clearance(0.)
        candidate=0.
        if min(current,neutral)<.0035:
            offsets=[-.05,-.025,0.,.025,.05]
            scored=[(clearance(x)-.002*abs(x),x) for x in offsets]
            candidate=max(scored)[1]
            if clearance(candidate)<neutral+.00025:candidate=0.
        self._guard_offset+=float(np.clip(candidate-self._guard_offset,-.012,.012))
        command=base.copy();command[0]=np.clip(base[0]+self._guard_offset,*limits)
        p.set_digit(1,command)
        p.clearance_guard_count+=int(abs(self._guard_offset)>1e-6)
        p.min_predicted_clearance=min(p.min_predicted_clearance,current)

    def coordinate_approach(self,t,cmd_on,n):
        """Phase-gated learned residual over the validated actuator stack.

        Observe actual clearance, its closing rate, joint velocity, key force
        and carriage velocity. Correct index splay, horizontal braking and Z
        lift during early F approach, before the original key target is due.
        No direct writes to the plant state or acceptance thresholds.
        """
        if self.coord is None or n!=65 or self.transition_goal is None:return
        p=self.p;u=(t-cmd_on)/.050
        if u<-.02:return
        if u>=1.:
            if self.coord_last is not None:
                p.set_palm(self.transition_goal);q=p.park_pose(1);q[0]=self.index_splay;q[1]=self.index_lift;p.set_digit(1,q)
                self.coord_last=None;self.transition_goal=None
            return
        a=p.model.geom('finger_0_cmc_flex_link').id;b=p.model.geom('finger_1_mcp_link').id
        dist=float(mujoco.mj_geomDistance(p.model,p.data,a,b,.1,None))
        rate=0. if self.coord_last is None else (dist-self.coord_last[1])/max(.001,t-self.coord_last[0])
        self.coord_last=(t,dist)
        opposition=float(p.data.qpos[p.fq[0][0]]);opv=float(p.data.qvel[p.fv[0][0]])
        risk=float(np.clip((.003-dist)/.003+max(0.,-rate)*.012/.003+max(0.,-opv)*.012,0.,1.))
        # Fade out smoothly before note-on, never modify original press clock.
        envelope=1.-smooth((u-.55)/.45)
        force=float(p._contact[n]);envelope*=max(0.,1.-force/.5)
        bias,gain,brake,lift=self.coord[:4]
        q=p.park_pose(1);q[0]=self.index_splay-envelope*(.07*bias+.09*gain*risk);q[1]=self.index_lift
        p.set_digit(1,q)
        pose=self.transition_goal.copy()
        vx=float(p.data.qvel[p.pv[0]])
        pose[0]-=envelope*float(np.clip(.006*brake*vx,-.003,.003))
        pose[2]+=envelope*.003*lift*risk
        p.set_palm(pose)
        self.coord_trace.append(dict(t=t,phase=u,clearance_mm=1000*dist,clearance_rate=rate,thumb_opposition=opposition,thumb_speed=opv,palm_vx=vx,key_force=force,risk=risk,index_splay=float(q[0]),palm_x=float(pose[0]),palm_z=float(pose[2])))
    def coordinate_thumb_brake(self,t,cmd_on,n):
        # Opposition can still be travelling toward the index at transfer.
        # A learned, bounded velocity-compensation residual fades before
        # the physical strike; the original world-space controller remains.
        if self.coord is None or len(self.coord)<5 or n!=65:return
        u=(t-cmd_on)/.040
        if not -.025<=u<1.:return
        p=self.p;v=float(p.data.qvel[p.fv[0][0]])
        q=p.data.ctrl[p.fa[0]].copy()
        kick=(1.-smooth(u))*float(np.clip(-v*.012*self.coord[4],0.,.075))
        q[0]=float(np.clip(q[0]+kick,-.95,.95));p.set_digit(0,q)
        if self.coord_trace:self.coord_trace[-1]['thumb_brake_rad']=kick
    def screened_inactive_recovery(self,reference):
        """Pre-position only ring/pinky while F thumb holds its key.

        Screen delayed nominal CAD geometry over a short position-command
        segment. The active thumb's intended pad contact may persist; no
        other nominal finger/key or interdigit penetration is accepted.
        """
        p=self.p;digits=tuple(reference);probe=mujoco.MjData(p.model)
        pairs=[(x,y) for x,dx in p.owner.items() for y,dy in p.owner.items() if dx==1 and dy==0] if 1 in digits else []
        for a in (0.,.33,.67,1.):
            probe.qpos[:]=p.data.qpos
            for i in digits:
                probe.qpos[p.fq[i]]=(1.-a)*p.data.qpos[p.fq[i]]+a*reference[i]
            mujoco.mj_forward(p.model,probe)
            if any(probe.site_xpos[p.tip[i],2]<p.target(n)[2]+.005 for i,n in ((1,67),(3,71),(4,72)) if i in digits):
                p.inactive_prep_rejects+=1;return
            if pairs and min(float(mujoco.mj_geomDistance(p.model,probe,x,y,.1,None)) for x,y in pairs)<.002:
                p.inactive_index_prep_rejects+=1;return
            for c in probe.contact:
                x,y=int(c.geom1),int(c.geom2)
                if c.dist>=-.00005:continue
                if x in p.owner and y in p.owner and p.owner[x]!=p.owner[y]:
                    p.inactive_prep_rejects+=1;return
                k=p.key_geoms.get(x,p.key_geoms.get(y))
                owner=p.owner.get(x,p.owner.get(y))
                if k is not None and owner is not None and not (owner==0 and k==65 and p.pad[0] in (x,y)):
                    p.inactive_prep_rejects+=1;return
        for i in digits:p.set_digit(i,reference[i])
        p.inactive_prep_accepts+=1
        if 1 in digits:p.inactive_index_prep_accepts+=1

    def press(self,d,n,on,hold=.16,early_mm=0.,thumb_prep=0.,quick_release=False,early_yaw=0.,recovery_prep=None,lead_on=.105,lead_off=.055):
        p=self.p;lead_on,lead_off=self.note_leads.get(n,(lead_on,lead_off));cmd_on=on-lead_on;cmd_off=on+hold-lead_off
        self.cues.append(Cue(n,cmd_on,cmd_off));self.beats.append(dict(midi=n,on=on,off=on+hold,command_on=cmd_on,command_off=cmd_off))
        if p.data.time>cmd_on+.001:raise ValueError('missed immutable press preparation deadline')
        self.phase='press';stable=0;released_at=None
        clearance=max(.0008,.001*getattr(p,'f_release_clearance_mm',0.)) if n==65 else .0008
        if recovery_prep is not None:prep_start,prep_q=self.current()
        if early_mm:
            initial_pose=p.palm_pose().copy()
            initial_tips={i:p.data.site_xpos[p.tip[i]].copy() for i in self.assign if i!=d}
            self.assign={d:n};self.pos={d:self.pos[d]}
        while p.data.time<cmd_off+.30:
            t=p.data.time
            if round(t/p.dt)%5==0:
                if early_mm and t>=on+self.early_start:
                    # Small lateral preparation during the intended E hold.
                    # Middle finger remains commanded in world coordinates.
                    a=smooth((t-on-self.early_start)/self.early_duration)
                    # Only pre-position further after the actual physical
                    # key-off; E remains under its original world-space IK
                    # and the release-clearance gate below is unchanged.
                    if released_at is None and t>=cmd_off and not p._pressed[n] and any(e['type']=='key_off' and e['midi']==n for e in p.events):
                        released_at=t
                    b=smooth((t-released_at)/.018) if released_at is not None else 0.
                    shift=np.array([.001*(early_mm*a+self.release_x*b),0.,.001*self.release_z*b])
                    pose=initial_pose.copy();pose[:3]+=shift;pose[3]+=early_yaw*a;p.set_palm(pose)
                    for i,tip in initial_tips.items():p.set_digit(i,p.inverse(i,tip+shift+np.array([.001*(thumb_prep if i==0 else 0.)*a,0.,.009*a])))
                if recovery_prep is not None and t>=on+.020:
                    # Prepare other digits and yaw during actual F hold; thumb's
                    # physical strike/release remains the same feedback law.
                    goal,gq,fraction=recovery_prep
                    a=fraction*smooth((t-on-.020)/.110)
                    if getattr(p,"inactive_prep",False):
                        self.screened_inactive_recovery({i:prep_q[i]+(gq[i]-prep_q[i])*a for i in (3,4)})
                        index_fraction=float(getattr(p,"inactive_index_prep",0.))
                        if index_fraction and t>=on+.035:
                            self.screened_inactive_recovery({1:prep_q[1]+(gq[1]-prep_q[1])*index_fraction*smooth((t-on-.035)/.095)})
                    else:
                        p.set_palm(prep_start+(goal-prep_start)*a)
                        for i in FINGERS:
                            if i!=d:p.set_digit(i,prep_q[i]+(gq[i]-prep_q[i])*a)
                if self.release_boost and t>=cmd_off and not p._pressed[n] and any(e['type']=='key_off' and e['midi']==n for e in p.events):
                    # No release shortcut before the recorded physical event.
                    # Increase the world-space rest target increment only
                    # after key-off; physical depth/force/tip gates still apply.
                    self.pos[d]=min(p.target(n)[2]+.004,self.pos[d]+.001*self.release_boost)
                self.coordinate_approach(t,cmd_on,n)
                self.control(d if cmd_on<=t<cmd_off else None)
                self.coordinate_thumb_brake(t,cmd_on,n)
                if n==65 and getattr(p,"clearance_guard",False):
                    idx=p.park_pose(1);idx[0]=self.index_splay;idx[1]=self.index_lift;self.guarded_index(idx)
                if self.release_extra and quick_release and t>=cmd_off and not p._pressed[n] and any(e['type']=='key_off' and e['midi']==n for e in p.events):
                    # Only after confirmed real key-off, target additional
                    # world-space clearance using the existing position
                    # actuator. The physical release gate stays unchanged.
                    point=p.target(n)+[0.,0.,.004+.001*self.release_extra]
                    p.set_digit(d,p.inverse(d,point))
            self.step()
            if t>=on+hold:
                good=all(not p._pressed[k] and p.depth_m(k)<.001 and p._contact[k]<.01 for k in self.assign.values())
                stable=stable+1 if good else 0
                cleared=p.data.site_xpos[p.tip[d]][2]>p.target(n)[2]+clearance
                if quick_release and good and cleared:break
                if stable>=10 and (n!=65 or not getattr(p,'f_release_clearance_mm',0.) or cleared):break
        if p._pressed[n] or p.depth_m(n)>=.001:raise ValueError('failed to release')
        if n==65 and getattr(p,'f_release_clearance_mm',0.) and p.data.site_xpos[p.tip[d]][2]<=p.target(n)[2]+clearance:
            raise ValueError('insufficient measured F release clearance')
    def park_index(self,seconds=.10):
        """Lift/retract the released D index before E is pressed.
        Other fingers stay at their released physical pose; log real contacts.
        """
        p=self.p;d=1;sp,sq=self.current();g={i:q.copy() for i,q in sq.items()};g[d]=p.park_pose(d);g[d][0]=self.index_splay;g[d][1]=self.index_lift
        if not self.path(sp,g,0.,sp,sq):raise ValueError('index park path rejected')
        self.assign.pop(d,None);self.pos.pop(d,None);self.phase='index_park'
        for i in range(round(seconds/p.dt)):
            if i%5==0:p.set_digit(d,sq[d]+(g[d]-sq[d])*smooth((i+1)*p.dt/seconds))
            self.step()
        p.set_digit(d,g[d])
    def current(self):return self.p.palm_pose(),{d:self.p.data.qpos[self.p.fq[d]].copy() for d in FINGERS}
    def transition_q(self,d,start,end,u,phase):
        if phase=="recovery":
            fraction=getattr(self,"recovery_index_fraction",None) if d==1 else None
            u=min(1.,u/max(.001,getattr(self,"recovery_finger_fraction",1.) if fraction is None else fraction))
        a=smooth(u);q=start+(end-start)*a
        if phase=='cross' and d==0 and self.cross_phase:
            # Positive phase leads opposition, negative delays it. Screen
            # this same nonlinear path before commanding physical actuators.
            b=smooth(u+self.cross_phase*math.sin(math.pi*u))
            q[0]=start[0]+(end[0]-start[0])*b
        return q
    def pitch_reference(self,u,initial,phase):
        fraction=getattr(self,"pitch_return_fraction",1.) if phase=="cross" else getattr(self,"recovery_pitch_return_fraction",1.) if phase=="recovery" else 1.
        a=smooth(min(1.,u/max(.001,fraction)))
        return initial*(1.-a)+self.transition_pitch*4*a*(1.-a)
    def path(self,goal,goalq,arch,from_pose=None,from_q=None,phase=None):
        p=self.p;sp,sq=self.current() if from_pose is None else (from_pose,from_q);probe=mujoco.MjData(p.model)
        robust=phase=='cross' and getattr(self,'cross_robust',False)
        self._path_clearance=.1
        pairs=[(a,b) for a,da in p.owner.items() for b,db in p.owner.items() if da==1 and db in (0,2)] if robust else []
        for u in np.linspace(0,1,41):
            a=smooth(u);pose=sp+(goal-sp)*a;pose[2]+=arch*4*a*(1-a)
            probe.qpos[p.pq]=pose-ORIGIN;probe.qpos[p.roll_q]=p.roll_target
            if self.transition_pitch and hasattr(p,'pitch_q') and phase in ('cross','recovery'):
                probe.qpos[p.pitch_q]=self.pitch_reference(u,float(p.data.qpos[p.pitch_q]),phase)
            for d in FINGERS:probe.qpos[p.fq[d]]=self.transition_q(d,sq[d],goalq[d],u,phase)
            mujoco.mj_forward(p.model,probe)
            if not safe(p,probe):return False
            if robust and .075<=u<=.975:
                gap=min(float(mujoco.mj_geomDistance(p.model,probe,a,b,.1,None)) for a,b in pairs)
                self._path_clearance=min(self._path_clearance,gap)
        return True
    def cross_goal(self):
        p=self.p;target0=p.target(65)+[0,0,.004+.001*self.thumb_hover];bottom=p.target(65)-[0,0,p.contact_depth(65,p.target(65)[1])]
        # Search a real intermediate posture: F thumb, middle tip left of F
        # and elevated. No claim that it can support a held E in this stage.
        robust=getattr(self,'cross_robust',False)
        if robust and hasattr(p,'depth_compensation'):bottom[2]-=p.depth_compensation(0)
        rng=np.random.default_rng(3);good=[];sp,_=self.current()
        base=np.array([.057230460033801174,-.017488419998319446,.08411628031302194,.2995177107490383])
        base_m=np.array([.0167,.04065,.0791])
        probe=mujoco.MjData(p.model) if self.cross_search else None
        a_id=p.model.geom('finger_0_cmc_flex_link').id
        b_id=p.model.geom('finger_1_mcp_link').id
        for k in range(self.cross_search+1 if robust else 70000):
            if k==0:
                # Development waypoint only, still re-check actual start path
                # and load headroom for every independent episode.
                pose=np.array([.057230460033801174,-.017488419998319446,.08411628031302194,.2995177107490383])
                pose[0]+=self.cross_dx;pose[3]+=self.cross_dyaw
                m=np.array([.0167,.04065,.0791])
            elif k<=self.cross_search:
                pose=base+rng.uniform(-1,1,4)*[.010,.010,.006,.13]
                m=base_m+rng.uniform(-1,1,3)*[.009,.015,.012]
            else:
                if good:break
                pose=np.array([rng.uniform(.015,.065),rng.uniform(-.06,-.005),rng.uniform(.074,.088),rng.uniform(-.35,.35)])
                m=p.target(64).copy();m[2]+=rng.uniform(.02,.065);m[1]=rng.uniform(.012,.076);m[0]=rng.uniform(-.006,.018)
            try:
                q={d:p.park_pose(d) for d in FINGERS};q[1][0]=self.index_splay;q[1][1]=self.index_lift;q[0]=p.inverse(0,target0,pose);p.inverse(0,bottom,pose);q[2]=p.inverse(2,m,pose)
                # Require reach headroom at actual deepest contact across
                # anticipated palm/roll deflection, not nominal pose alone.
                original=p.roll_target
                try:
                    for a in (-.012,.012):
                        p.roll_target=original+a
                        for dx,dy,dz in ((0.,0.,.002),(.0007,0.,.0015),(-.0007,0.,.0015),(0.,.0007,.0015),(0.,-.0007,.0015)):
                            qbottom=p.inverse(0,bottom,pose+np.array([dx,dy,dz,0.]))
                            if qbottom[3]<.08:raise ValueError('thumb flex margin')
                finally:p.roll_target=original
            except ValueError:continue
            clearance=.0
            if self.cross_search and k<=self.cross_search:
                # Assess the thumb-CMC / parked-index gap throughout the
                # future F key descent, including realistic small carriage
                # tracking perturbations. Do not use key contact as a static
                # rejection at the intended bottom of the pressed F.
                clearance=.1
                try:
                    for dx in (0.,.0015,-.0015):
                        test_pose=pose+np.array([dx,0.,0.,0.])
                        probe.qpos[p.pq]=test_pose-ORIGIN;probe.qpos[p.roll_q]=p.roll_target
                        for d in FINGERS:probe.qpos[p.fq[d]]=q[d]
                        for u in (0.,.5,1.):
                            point=target0+(bottom-target0)*u
                            probe.qpos[p.fq[0]]=p.inverse(0,point,test_pose)
                            mujoco.mj_forward(p.model,probe)
                            dim=mujoco.mj_geomDistance(p.model,probe,a_id,b_id,.1,None)
                            if robust:
                                index_pairs=[(a,b) for a,da in p.owner.items() for b,db in p.owner.items() if da==1 and db in (0,2)]
                                dim=min(float(mujoco.mj_geomDistance(p.model,probe,a,b,.1,None)) for a,b in index_pairs)
                            clearance=min(clearance,dim)
                except ValueError:continue
                if clearance<.0004:continue
            for arch in (self.cross_arch,.018,.028,.04,.055):
                if self.transition_path(pose,q,arch,phase="cross"):
                    good.append((pose,q,arch,m,min(clearance,self._path_clearance) if robust else clearance));break
            if good and not self.cross_search:break
        if not good:raise ValueError('no statically clear thumb-under route')
        if self.cross_search:
            def cost(a):
                travel=np.linalg.norm(a[0][:3]-sp[:3])+.03*abs(a[0][3]-sp[3])
                return travel+.5*a[2]-(9. if robust else 2.)*a[4]
            return min(good,key=cost)[:4]
        return min(good,key=lambda a:a[2])[:4]
    def transition_path(self,goal,goalq,arch,phase=None):
        if not self.stage_lift_mm:return self.path(goal,goalq,arch,phase=phase)
        sp,sq=self.current();lift=np.array([0.,0.,.001*self.stage_lift_mm,0.])
        old=self.transition_pitch
        try:
            self.transition_pitch=0.
            if not self.path(sp+lift,sq,0.,from_pose=sp,from_q=sq,phase=phase):return False
            self.transition_pitch=old
            if not self.path(goal+lift,goalq,.004,from_pose=sp+lift,from_q=sq,phase=phase):return False
            self.transition_pitch=0.
            return self.path(goal,goalq,0.,from_pose=goal+lift,from_q=goalq,phase=phase)
        finally:self.transition_pitch=old

    def staged_move(self,goal,goalq,arch,seconds,phase,handoff_deadline=None):
        if not self.stage_lift_mm:return self.move(goal,goalq,arch,seconds,phase,handoff_deadline)
        sp,sq=self.current();lift=np.array([0.,0.,.001*self.stage_lift_mm,0.])
        old=self.transition_pitch
        try:
            self.transition_pitch=0.
            self.move(sp+lift,sq,0.,.085,phase)
            self.moves[-1]['segment']='lift'
            self.transition_pitch=old
            self.move(goal+lift,goalq,.004,seconds,phase)
            self.moves[-1]['segment']='translate'
            self.transition_pitch=0.
            self.move(goal,goalq,0.,.085,phase,handoff_deadline)
            self.moves[-1]['segment']='lower'
        finally:self.transition_pitch=old

    def predicted_cross_handoff(self,phase="cross"):
        """Short-horizon nominal clearance certificate for F or G preparation.
        The delivered measurements are delayed/noisy; this cannot prove
        real safety. Retain actual physical contact/deadline acceptance.
        """
        p=self.p
        if not getattr(p,'predictive_handoff',False):return False
        p.predictive_attempts+=1
        if abs(float(p.data.qvel[p.pitch_v]))>1.5:return False
        probe=mujoco.MjData(p.model)
        pairs=[(a,b) for a,da in p.owner.items() for b,db in p.owner.items() if da==1 and db in (0,2)]
        keyz=p.target(65)[2]
        for horizon in (0.,.006,.012,.018):
            probe.qpos[:]=p.data.qpos
            mujoco.mj_integratePos(p.model,probe.qpos,p.data.qvel,horizon)
            if abs(probe.qpos[p.pitch_q])>.04:return False
            mujoco.mj_forward(p.model,probe)
            if not safe(p,probe):return False
            if phase=='cross':
                if probe.site_xpos[p.tip[0],2]<keyz+.0015:return False
            else:
                # Recovery has all five hovering above their prospective keys;
                # continue to require positive estimated pad clearance.
                if any(probe.site_xpos[p.tip[d],2]<p.target(n)[2]+.0015 for d,n in enumerate((65,67,69,71,72))):return False
            if min(float(mujoco.mj_geomDistance(p.model,probe,a,b,.1,None)) for a,b in pairs)<.0005:return False
        p.predictive_accepts+=1
        if phase=="recovery":p.predictive_recovery_accepts+=1
        return True

    def trajectory_ready(self,phase,goal,goalq):
        """Measured motion forecast for an overlapping preparation handoff.
        Same settled pose envelope must be reached by 18 ms; this is a
        planning prediction, not the independent physical acceptance gate.
        """
        p=self.p
        if not getattr(p,"trajectory_handoff",False):return False
        p.trajectory_attempts+=1
        if abs(float(p.data.qvel[p.pitch_v]))>1.2 or abs(float(p.data.qpos[p.pitch_q]))>.04:return False
        if max(np.max(abs(p.data.qpos[p.fq[d]]-goalq[d])) for d in FINGERS)>.12:return False
        probe=mujoco.MjData(p.model)
        pairs=[(a,b) for a,da in p.owner.items() for b,db in p.owner.items() if da<db]
        for horizon in (0.,.006,.012,.018):
            probe.qpos[:]=p.data.qpos
            mujoco.mj_integratePos(p.model,probe.qpos,p.data.qvel,horizon)
            if abs(probe.qpos[p.pitch_q])>.04:return False
            mujoco.mj_forward(p.model,probe)
            if not safe(p,probe):return False
            targets=((0,65),) if phase=="cross" else tuple(enumerate((65,67,69,71,72)))
            if any(probe.site_xpos[p.tip[d],2]<p.target(n)[2]+.002 for d,n in targets):return False
            if min(float(mujoco.mj_geomDistance(p.model,probe,a,b,.1,None)) for a,b in pairs)<.00075:return False
        # Explicit convergence to the previous position envelope, not
        # skipping the forecast because some fingers happen to be inactive.
        if abs(probe.qpos[p.pitch_q])>=.025:return False
        if max(np.max(abs(probe.qpos[p.fq[d]]-goalq[d])) for d in FINGERS)>=.085:return False
        predicted_pose=probe.qpos[p.pq]+ORIGIN
        if np.linalg.norm((predicted_pose-goal)[:3])>=.002 or abs((predicted_pose-goal)[3])>=.04:return False
        p.trajectory_accepts+=1
        if phase=="cross":p.trajectory_cross_accepts+=1
        else:p.trajectory_recovery_accepts+=1
        return True

    def cross_pitch_command(self,reference):
        """Oppose excessive downward wrist pitch velocity during return.
        Uses measured encoder velocity, with bounded position reference lead;
        torque and cable dynamics remain governed by the existing drive.
        """
        p=self.p;gain=float(getattr(p,"cross_pitch_brake",0.))
        residual_gain=float(getattr(p,"cross_pitch_residual",0.))
        if not (gain or residual_gain):return reference
        measured=float(p.data.qpos[p.pitch_q]);velocity=float(p.data.qvel[p.pitch_v])
        offset=0.
        if velocity<0. and measured+velocity*.025<=reference+.005:
            offset=float(np.clip(-gain*velocity,0.,.025))
            p.cross_pitch_brake_count+=int(offset>1.e-8)
            p.cross_pitch_brake_max_rad=max(p.cross_pitch_brake_max_rad,offset)
        # Neutral-return correction only: reduce observed signed position
        # error without injecting direct wrist torque or changing the beat.
        # Fade in continuously as the nominal lift reaches zero.
        blend=1.-smooth(abs(reference)/.02)
        residual=float(np.clip(residual_gain*(reference-measured)*blend,-.022,.022))
        if residual_gain:
            p.cross_pitch_residual_count+=int(abs(residual)>1.e-8)
            p.cross_pitch_residual_max_rad=max(p.cross_pitch_residual_max_rad,abs(residual))
        return reference+float(np.clip(offset+residual,-.025,.025))

    def recovery_pitch_command(self,reference):
        """Measured signed position/velocity correction near neutral."""
        p=self.p;gain=float(getattr(p,"recovery_pitch_residual",0.))
        if not gain:return reference
        q=float(p.data.qpos[p.pitch_q]);v=float(p.data.qvel[p.pitch_v])
        blend=1.-smooth(abs(reference)/.02)
        correction=float(np.clip(blend*(gain*(reference-q)-.012*v),-.025,.025))
        p.recovery_pitch_residual_count+=int(abs(correction)>1.e-8)
        p.recovery_pitch_residual_max_rad=max(p.recovery_pitch_residual_max_rad,abs(correction))
        return reference+correction

    def recovery_palm_command(self,pose,goal):
        """Bounded vertical carriage lead opposing measured descent.
        Only uses delayed carriage encoder/velocity and nominal reference.
        """
        p=self.p;gain=float(getattr(p,'recovery_palm_brake',0.))
        if not gain:return pose
        vz=float(p.data.qvel[p.pv[2]])
        if vz>=0. or p.palm_pose()[2]-goal[2]>.012:return pose
        dz=float(np.clip(-vz*gain,0.,.0025))
        command=np.asarray(pose).copy();command[2]+=dz
        p.recovery_palm_brake_count+=int(dz>1e-8)
        p.recovery_palm_brake_max_m=max(p.recovery_palm_brake_max_m,dz)
        return command

    def recovery_brake_command(self,d,base,phase="recovery"):
        """Bounded virtual vertical damping on an inactive recovering finger.

        Estimate future pad approach using delivered encoder velocities and
        nominal CAD Jacobian. Request only existing joint-position inputs;
        never read actual simulator contact or directly alter physical state.
        """
        p=self.p;channel="cross_thumb_brake" if phase=="cross" else "recovery_brake"
        gain=float(getattr(p,channel,0.))
        if not gain:return base
        n=(65,67,69,71,72)[d];tip=p.data.site_xpos[p.tip[d]]
        jac=np.zeros((3,p.model.nv));mujoco.mj_jacSite(p.model,p.data,jac,None,p.tip[d])
        speed=float(jac[2]@p.data.qvel)
        clearance=float(tip[2]-p.target(n)[2])
        predicted=clearance+speed*float(getattr(p,"recovery_brake_horizon",.018))
        if speed>=-.015 or predicted>.0035:return base
        dz=float(np.clip(-speed*gain,0.,.001*float(getattr(p,"recovery_brake_cap_mm",3.))))
        j=jac[2,p.fv[d]];delta=np.clip(dz*j/(float(j@j)+1.e-6),-.075,.075)
        limits=p.model.actuator_ctrlrange[p.fa[d]]
        command=np.clip(np.asarray(base)+delta,limits[:,0],limits[:,1])
        setattr(p,channel+"_count",getattr(p,channel+"_count",0)+1)
        setattr(p,channel+"_max_m",max(getattr(p,channel+"_max_m",0.),dz))
        return command

    def move(self,goal,goalq,arch,seconds,phase,handoff_deadline=None):
        p=self.p;sp,sq=self.current();self.assign={};self.phase=phase
        if not self.path(goal,goalq,arch,phase=phase):raise ValueError('transition path rejected by static collision check')
        t0=p.data.time;pitch0=float(p.data.qpos[p.pitch_q]) if self.transition_pitch and hasattr(p,'pitch_q') else None
        pitch_peak=abs(pitch0 or 0.)
        for i in range(round(seconds/p.dt)):
            if i%5==0:
                u=min(1.,(i+1)*p.dt/seconds);a=smooth(u);pose=sp+(goal-sp)*a;pose[2]+=arch*4*a*(1-a);p.set_palm(self.recovery_palm_command(pose,goal) if phase=="recovery" and u>.55 else pose)
                if pitch0 is not None:
                    pitch_ref=self.pitch_reference(u,pitch0,phase)
                    p.set_pitch(self.cross_pitch_command(pitch_ref) if phase=="cross" and u>.35 else self.recovery_pitch_command(pitch_ref) if phase=="recovery" and u>.35 else pitch_ref)
                for d in FINGERS:
                    q=self.transition_q(d,sq[d],goalq[d],u,phase)
                    if phase=="recovery" and u>.55:q=self.recovery_brake_command(d,q)
                    if phase=="cross" and d==0 and u>.35:q=self.recovery_brake_command(d,q,"cross")
                    p.set_digit(d,q)
                if phase=="cross":self.guarded_index(self.transition_q(1,sq[1],goalq[1],u,phase))
            self.step()
            if pitch0 is not None:pitch_peak=max(pitch_peak,abs(float(p.data.qpos[p.pitch_q])))
        p.set_palm(goal)
        if pitch0 is not None:p.set_pitch(0.)
        for d in FINGERS:p.set_digit(d,goalq[d])
        stable=0;early_handoff=False;ff_samples=0;ff_peak=0.;deadline_samples=[]
        probe=mujoco.MjData(p.model) if self.palm_ff else None
        for i in range(240):
            if phase=="recovery" and i%5==0 and pitch0 is not None and getattr(p,"recovery_pitch_residual",0.):p.set_pitch(self.recovery_pitch_command(0.))
            if phase=="recovery" and i%5==0 and getattr(p,"recovery_palm_brake",0.):p.set_palm(self.recovery_palm_command(goal,goal))
            if phase=="recovery" and i%5==0 and getattr(p,"recovery_brake",0.):
                for d in FINGERS:p.set_digit(d,self.recovery_brake_command(d,goalq[d]))
            if phase=="cross" and i%5==0:
                if pitch0 is not None and (getattr(p,"cross_pitch_brake",0.) or getattr(p,"cross_pitch_residual",0.)):p.set_pitch(self.cross_pitch_command(0.))
                self.guarded_index(goalq[1])
                if getattr(p,"cross_thumb_brake",0.):p.set_digit(0,self.recovery_brake_command(0,goalq[0],"cross"))
            if self.coord is not None and len(self.coord)>=6 and phase=='cross' and i%5==0:
                # Anticipate the approach collision while still tracking the
                # statically screened cross goal. A bounded opposition
                # velocity term brakes the active thumb before handoff.
                v=float(p.data.qvel[p.fv[0][0]])
                q=goalq[0].copy();q[0]+=float(np.clip(-v*.012*self.coord[5],0.,.060))
                p.set_digit(0,q)
            if self.palm_ff and i%5==0 and phase in ('cross','recovery'):
                # Temporary bounded position lead compensates for the
                # carriage lag. Screen the nominal-to-lead command segment
                # with final digit geometry, then verify actual contacts
                # during the full physical movement.
                err=goal-p.palm_pose()
                lead=float(np.clip(self.palm_ff*err[0]-self.palm_ff_damp*p.data.qvel[p.pv[0]],-self.palm_ff_cap,self.palm_ff_cap))
                for factor in (1.,.5,0.):
                    command=goal.copy();command[0]+=lead*factor
                    valid=True
                    for a in np.linspace(0.,1.,7):
                        probe.qpos[p.pq]=goal-ORIGIN;probe.qpos[p.pq[0]]+=a*lead*factor
                        probe.qpos[p.roll_q]=p.roll_target
                        for d in FINGERS:probe.qpos[p.fq[d]]=goalq[d]
                        mujoco.mj_forward(p.model,probe)
                        if not safe(p,probe):valid=False;break
                    if valid:
                        p.set_palm(command)
                        ff_samples+=int(factor!=0);ff_peak=max(ff_peak,abs(lead*factor))
                        break
            self.step();err=p.palm_pose()-goal
            good=np.linalg.norm(err[:3])<.0005 and abs(err[3])<.009 and (pitch0 is None or abs(p.data.qpos[p.pitch_q])<.009) and all(np.max(abs(p.data.qpos[p.fq[d]]-goalq[d]))<.018 for d in FINGERS)
            stable=stable+1 if good else 0
            if stable>=10:break
            if handoff_deadline is not None and abs(p.data.time-handoff_deadline)<.026 and round(p.data.time/p.dt)%2==0:
                deadline_samples.append(dict(t_rel_ms=1000*(p.data.time-handoff_deadline),
                    xyz_error_mm=float(1000*np.linalg.norm(err[:3])),xyz_velocity_m_s=p.data.qvel[p.pv[:3]].tolist(),
                    yaw_error_rad=float(err[3]),finger_errors_rad=[float(np.max(abs(p.data.qpos[p.fq[d]]-goalq[d]))) for d in FINGERS],
                    pitch_rad=float(p.data.qpos[p.pitch_q]) if pitch0 is not None else None,
                    pitch_velocity_rad_s=float(p.data.qvel[p.pitch_v]) if pitch0 is not None else None,
                    tip_clearance_mm=[float(1000*(p.data.site_xpos[p.tip[d]][2]-p.target(n)[2])) for d,n in enumerate((65,67,69,71,72))]))
            handoff_lead=float(getattr(p,"handoff_advance",0.))
            if handoff_deadline is not None and p.data.time>=handoff_deadline-max(.001,handoff_lead):
                # Start the actual closed-loop key controller at its original
                # deadline only if the carriage and every finger are already
                # close, not during the large clearance movement. The physical
                # key timing, contacts, rearm and actual thumb crossing gates
                # remain unchanged.
                residual=max(np.max(abs(p.data.qpos[p.fq[d]]-goalq[d])) for d in FINGERS)
                pose_ready=np.linalg.norm(err[:3])<.002 and abs(err[3])<.04 and residual<.085
                if pose_ready:
                    pitch_ready=pitch0 is None or (abs(p.data.qpos[p.pitch_q])<.025 and abs(p.data.qvel[p.pitch_v])<.5)
                    before_deadline=p.data.time<handoff_deadline-.001
                    predicted_ready=(before_deadline or not pitch_ready) and phase in ('cross','recovery') and pitch0 is not None and abs(p.data.qpos[p.pitch_q])<.025 and self.predicted_cross_handoff(phase)
                    # Early transfer only after a nominal measured clearance
                    # forecast. press() still waits until its immutable
                    # command_on, with inactive position controllers.
                    if predicted_ready or (pitch_ready and not before_deadline):
                        if before_deadline:p.advanced_handoff_count+=1
                        early_handoff=True;break
                if phase in ("cross","recovery") and pitch0 is not None and np.linalg.norm(err[:3])<.002 and abs(err[3])<.04 and self.trajectory_ready(phase,goal,goalq):
                    early_handoff=True;break
        p.set_palm(goal)
        if phase=="recovery" and pitch0 is not None and getattr(p,"recovery_pitch_residual",0.):p.set_pitch(0.)
        if phase=="cross":
            p.set_digit(0,goalq[0]);self.transition_goal=goal.copy()
            if pitch0 is not None and (getattr(p,"cross_pitch_brake",0.) or getattr(p,"cross_pitch_residual",0.)):p.set_pitch(0.)
        self.moves.append(dict(deadline_samples=deadline_samples,pitch_peak_rad=pitch_peak,pitch_end_rad=float(p.data.qpos[p.pitch_q]) if pitch0 is not None else None,ff_samples=ff_samples,ff_peak_mm=ff_peak*1000,phase=phase,planned=seconds,actual=p.data.time-t0,arch=arch,early_handoff=early_handoff,residual_xyz_mm=float(1000*np.linalg.norm((p.palm_pose()-goal)[:3])),residual_finger_rad=float(max(np.max(abs(p.data.qpos[p.fq[d]]-goalq[d])) for d in FINGERS)),from_pose=sp.tolist(),to_pose=goal.tolist()))
    def recover_goal(self,fast=False):
        p=self.p
        for yaw in ((.18,.14,.22,-.18) if fast else (-.18,)):
            g=[(d,n,yaw,.12) for d,n in enumerate((65,67,69,71,72))]
            try:
                pose,_=feasible_group_pose(p,g,False)
                q={d:p.inverse(d,p.target(n)+[0,0,.004+.001*self.group_hover+(.001*self.recovery_thumb_lift if d==0 else 0.)+(.001*getattr(self,"recovery_pinky_hover",0.) if d==4 else 0.)],pose) for d,n,_,_ in g}
            except ValueError:continue
            for arch in (self.recovery_arch,.018,.028,.04,.055):
                if self.transition_path(pose,q,arch,phase="recovery" if hasattr(p,"wrist_route") and np.any(p.wrist_route) else None):return pose,q,arch
        raise ValueError('no clear recovery path toward G')
    def execute(self,gap=.95,follow=.95,sequence=False,fast=False,early_mm=0.,thumb_prep=0.,cross_time=None,recovery_time=None,park_index=False,handoff=False,quick_release=False,early_yaw=0.,recovery_prep=0.,index_splay=0.,index_lift=-.50,cross_phase=0.,cross_dx=0.,cross_dyaw=0.,cross_arch=.018,release_x=0.,release_z=0.,early_start=.025,early_duration=.12,release_boost=0.,palm_ff=0.,palm_ff_cap=.008,palm_ff_damp=0.,recovery_arch=.018,cross_search=0,release_extra=0.,coord=None,lead_on=.105,thumb_lead_on=None,lead_off=.055,recovery_thumb_lift_mm=0.,transition_pitch=0.,stage_lift_mm=0.,pre_thumb_hover_mm=0.,cross_thumb_hover_mm=0.,recovery_hover_mm=0.,cross_lead_extra=0.,recovery_lead_extra=0.,note_leads=None,cross_robust=False,recovery_pitch_lift=None,recovery_pinky_hover_mm=0.,pitch_return_fraction=1.,recovery_finger_fraction=1.,recovery_pitch_return_fraction=1.,recovery_index_fraction=None):
        p=self.p;self.index_splay=index_splay;self.index_lift=index_lift;self.cross_phase=cross_phase;self.cross_dx=cross_dx;self.cross_dyaw=cross_dyaw;self.cross_arch=cross_arch;self.release_x=release_x;self.release_z=release_z;self.early_start=early_start;self.early_duration=early_duration;self.release_boost=release_boost;self.palm_ff=palm_ff;self.palm_ff_cap=palm_ff_cap;self.palm_ff_damp=palm_ff_damp;self.recovery_arch=recovery_arch;self.cross_search=cross_search;self.cross_robust=bool(cross_robust);self.release_extra=release_extra;self.coord=coord;self.transition_pitch=transition_pitch;self.stage_lift_mm=stage_lift_mm;self.note_leads={} if note_leads is None else {int(n):tuple(v) for n,v in note_leads.items()}
        self.pitch_return_fraction=float(pitch_return_fraction);self.recovery_finger_fraction=float(recovery_finger_fraction);self.recovery_pitch_return_fraction=float(recovery_pitch_return_fraction);self.recovery_index_fraction=recovery_index_fraction
        if thumb_lead_on is None:thumb_lead_on=lead_on
        try:
            first=.30 if not sequence else .30+2*gap
            if sequence:
                self.press(0,60,.30,lead_on=thumb_lead_on,lead_off=lead_off);self.thumb_hover=pre_thumb_hover_mm;self.press(1,62,.30+gap,lead_on=lead_on,lead_off=lead_off)
                if park_index:self.park_index(min(.10,gap-.30))
            self.press(2,64,first,early_mm=early_mm,thumb_prep=thumb_prep,quick_release=quick_release,early_yaw=early_yaw,lead_on=lead_on,lead_off=lead_off)
            self.thumb_hover=cross_thumb_hover_mm
            pose,q,arch,m=self.cross_goal()
            self.staged_move(pose,q,arch,cross_time if cross_time is not None else .20 if thumb_prep else .26 if early_mm else .32 if fast else .48,'cross',first+gap-self.note_leads.get(65,(thumb_lead_on+cross_lead_extra,lead_off))[0] if handoff else None)
            self.assign={0:65};self.pos={0:p.target(65)[2]+.004+.001*self.thumb_hover}
            f_on=first+gap
            preparation=None
            if recovery_prep:
                pg,pq,_=self.recover_goal(fast);preparation=(pg,pq,recovery_prep)
            self.press(0,65,f_on,quick_release=quick_release,recovery_prep=preparation,lead_on=thumb_lead_on+cross_lead_extra,lead_off=lead_off)
            self.thumb_hover=0.;self.group_hover=recovery_hover_mm;self.recovery_thumb_lift=recovery_thumb_lift_mm;self.recovery_pinky_hover=float(recovery_pinky_hover_mm)
            if recovery_pitch_lift is not None:self.transition_pitch=float(recovery_pitch_lift)
            goal,qg,archg=self.recover_goal(fast);self.staged_move(goal,qg,archg,recovery_time if recovery_time is not None else .24 if fast else .36,'recovery',f_on+follow-self.note_leads.get(67,(lead_on+recovery_lead_extra,lead_off))[0] if handoff else None)
            self.assign={d:n for d,n in enumerate((65,67,69,71,72))};self.pos={d:p.target(n)[2]+.004+.001*self.group_hover+(.001*self.recovery_thumb_lift if d==0 else 0.)+(.001*getattr(self,"recovery_pinky_hover",0.) if d==4 else 0.) for d,n in self.assign.items()}
            self.press(1,67,f_on+follow,lead_on=lead_on+recovery_lead_extra,lead_off=lead_off)
            if sequence:
                for j,n in enumerate((69,71,72),2):self.press(j,n,f_on+follow+(j-1)*gap,lead_on=lead_on+recovery_lead_extra,lead_off=lead_off)
        except ValueError as e:self.failed=str(e)
    def run(self,*args,**kwargs):
        self.execute(*args,**kwargs)
        return self.evaluate(sequence=kwargs.get('sequence',args[2] if len(args)>2 else False))
    def evaluate(self,sequence=False):
        p=self.p
        score=match_events(self.cues,p.events)
        expected=[60,62,64,65,67,69,71,72] if sequence else [64,65,67];actual=[e['midi'] for e in p.events if e['type']=='key_on']
        lookup={(b['midi'],typ,round(b['command_'+name],7)):b[name] for b in self.beats for typ,name in [('key_on','on'),('key_off','off')]}
        errors=[1000*(e['actual_s']-lookup[(e['midi'],e['type'],round(e['cue_s'],7))]) for e in score['matches']]
        crossing=[c for c in self.cross if abs(c[1])<=.005 and c[2]>=.012 and abs(c[3])<.04]
        cross_ok=bool(self.cross and self.cross[0][1]<0 and self.cross[-1][1]>0 and crossing)
        rearmed=all(not p._pressed[n] and p.depth_m(n)<.001 for n in p.notes)
        ok=bool(self.failed is None and actual==expected and not(score['missing'] or score['extras'] or self.wrong or self.nonpad or self.inter or self.breach) and rearmed and len(errors)==2*len(expected) and max(map(abs,errors),default=1000)<=35 and np.percentile(np.abs(errors),95)<=20 and cross_ok)
        return dict(success=ok,failure=self.failed,failure_state=None if self.failed is None else dict(t=float(p.data.time),phase=self.phase,palm=p.palm_pose().tolist(),pitch=float(p.data.qpos[p.pitch_q]) if hasattr(p,"pitch_q") else None,digits={d:p.data.qpos[p.fq[d]].tolist() for d in FINGERS},tips={d:p.data.site_xpos[p.tip[d]].tolist() for d in FINGERS}),expected=expected,observed=actual,score=score,events=p.events,beats=self.beats,
            p95_abs_ms=float(np.percentile(np.abs(errors),95)) if errors else None,max_abs_ms=max(map(abs,errors),default=None),
            actual_crossing=cross_ok,min_cross_separation_mm=min((1000*x[2] for x in crossing),default=None),cross_start_x_mm=1000*self.cross[0][1] if self.cross else None,cross_end_x_mm=1000*self.cross[-1][1] if self.cross else None,
            peak_N=self.peak,wrong=self.wrong,nonpad=self.nonpad,inter=self.inter,breach=self.breach,rearmed=bool(rearmed),moves=self.moves,roll=p.roll_report(),trace=self.trace,cross=self.cross,collisions=self.collisions,contact_faults=self.contact_faults,coord_trace=self.coord_trace)
NETS=None
def init_worker(p1,short,thumb,wrist):
    global NETS
    torch.set_num_threads(1)
    nets=[load(n) for n in (p1,short,thumb)]
    w=policy_model();w.load_state_dict(torch.load(wrist,weights_only=True,map_location='cpu'));w.eval()
    NETS=(*nets,w)
def worker(args):
    i,seed,params,yaw,gap,follow,sequence,fast,early,prep,cross_time,recovery_time,park_index,handoff,quick_release,early_yaw,recovery_prep,index_splay,index_lift,cross_phase,cross_dx,cross_dyaw,cross_arch,release_x,release_z,early_start,early_duration,release_boost,palm_ff,palm_ff_cap,palm_ff_damp,recovery_arch,cross_search,release_extra=args
    task=Bridge(*NETS,params,seed,initial_yaw=yaw);r=task.run(gap,follow,sequence,fast,early,prep,cross_time,recovery_time,park_index,handoff,quick_release,early_yaw,recovery_prep,index_splay,index_lift,cross_phase,cross_dx,cross_dyaw,cross_arch,release_x,release_z,early_start,early_duration,release_boost,palm_ff,palm_ff_cap,palm_ff_damp,recovery_arch,cross_search,release_extra)
    if i:r.pop('trace')
    return r
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','wrist','out'):ap.add_argument('--'+n,type=Path,required=True)
    ap.add_argument('--seed',type=int,required=True);ap.add_argument('--count',type=int,default=1);ap.add_argument('--gap',type=float,default=.95);ap.add_argument('--follow',type=float,default=.95);ap.add_argument('--sequence',action='store_true');ap.add_argument('--fast',action='store_true');ap.add_argument('--early-mm',type=float,default=0.);ap.add_argument('--thumb-prep',type=float,default=0.);ap.add_argument('--workers',type=int,default=1);ap.add_argument('--cross-time',type=float);ap.add_argument('--recovery-time',type=float);ap.add_argument('--park-index',action='store_true');ap.add_argument('--handoff',action='store_true');ap.add_argument('--quick-release',action='store_true');ap.add_argument('--early-yaw',type=float,default=0.);ap.add_argument('--recovery-prep',type=float,default=0.);ap.add_argument('--index-splay',type=float,default=0.);ap.add_argument("--index-lift",type=float,default=-.50);ap.add_argument("--cross-phase",type=float,default=0.);ap.add_argument("--cross-dx",type=float,default=0.);ap.add_argument("--cross-dyaw",type=float,default=0.);ap.add_argument("--cross-arch",type=float,default=.018);ap.add_argument("--release-x",type=float,default=0.);ap.add_argument("--release-z",type=float,default=0.);ap.add_argument("--early-start",type=float,default=.025);ap.add_argument("--early-duration",type=float,default=.12);ap.add_argument("--release-boost",type=float,default=0.);ap.add_argument("--palm-ff",type=float,default=0.);ap.add_argument("--palm-ff-cap",type=float,default=.008);ap.add_argument("--palm-ff-damp",type=float,default=0.);ap.add_argument("--recovery-arch",type=float,default=.018);ap.add_argument("--cross-search",type=int,default=0);ap.add_argument("--release-extra",type=float,default=0.);a=ap.parse_args()
    rng=np.random.default_rng(a.seed);jobs=[];rows=[]
    for i in range(a.count):
        params=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)))
        jobs.append((i,a.seed+i,params,float(rng.uniform(.16,.21)),a.gap,a.follow,a.sequence,a.fast,a.early_mm,a.thumb_prep,a.cross_time,a.recovery_time,a.park_index,a.handoff,a.quick_release,a.early_yaw,a.recovery_prep,a.index_splay,a.index_lift,a.cross_phase,a.cross_dx,a.cross_dyaw,a.cross_arch,a.release_x,a.release_z,a.early_start,a.early_duration,a.release_boost,a.palm_ff,a.palm_ff_cap,a.palm_ff_damp,a.recovery_arch,a.cross_search,a.release_extra))
    paths=(a.p1,a.short,a.thumb,a.wrist)
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=paths) as pool:
        for i,r in enumerate(pool.map(worker,jobs)):
            rows.append(r)
            print(i,r['success'],r['failure'],r['observed'],'cross',r['actual_crossing'],r['min_cross_separation_mm'],'faults',r['wrong'],r['nonpad'],r['inter'],r['breach'],flush=True)
            if (i+1)%5==0 or i+1==len(jobs):
                json_write(a.out,dict(source=provenance(),seed=a.seed,gap=a.gap,follow=a.follow,sequence=a.sequence,fast=a.fast,early_mm=a.early_mm,thumb_prep=a.thumb_prep,cross_time=a.cross_time,recovery_time=a.recovery_time,park_index=a.park_index,handoff=a.handoff,quick_release=a.quick_release,early_yaw=a.early_yaw,recovery_prep=a.recovery_prep,index_splay=a.index_splay,index_lift=a.index_lift,cross_phase=a.cross_phase,cross_dx=a.cross_dx,cross_dyaw=a.cross_dyaw,cross_arch=a.cross_arch,release_x=a.release_x,release_z=a.release_z,early_start=a.early_start,early_duration=a.early_duration,release_boost=a.release_boost,palm_ff=a.palm_ff,palm_ff_cap=a.palm_ff_cap,palm_ff_damp=a.palm_ff_damp,recovery_arch=a.recovery_arch,cross_search=a.cross_search,release_extra=a.release_extra,rows=rows))
if __name__=='__main__':main()
