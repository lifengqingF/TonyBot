"""R1 physical spool + paired pull-only transmissions for selected finger joints.

Each spool is a real MuJoCo hinge with inertia, range, damping and motor torque.
Each fixed cable connects the spool to the finger through +/- pulley radii.
Tension = unilateral spring/damper from actual cable length/velocity; the
tendon actuator applies that tension to BOTH spool and finger. The old joint
position actuator is only a command interface and has zero gain/bias once
the cable drive is enabled. Fixed pulley moment arms are a route abstraction,
not a complete routing CAD model. Parameters are hypothetical.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
from xml.etree import ElementTree as ET
import math,numpy as np,mujoco
from .piano_tendon_scale import TendonPiano,augment_tendon
from .piano_p4 import FINGERS,THUMB_JOINTS
from .piano_p1 import JOINTS
from .piano import PianoKeyParams

@dataclass(frozen=True)
class SpoolParams:
    joint_radius:float=.007
    spool_radius:float=.005
    wrist_pitch_radius:float=.016
    wrist_route_radius:float=0.
    cable_stiffness:float=2400.
    cable_damping:float=1.8
    preload_N:float=2.5
    max_tension_N:float=28.
    inertia:float=6.e-6
    spool_limit:float=5.
    motor_stall_Nm:float=.13
    motor_no_load_rads:float=75.
    spool_kp:float=.11
    spool_kd:float=.0014
    joint_kp_scale:float=.60
    joint_kd_scale:float=1.25
    pitch_kp_scale:float|None=None
    pitch_kd_scale:float|None=None
    joint_friction_Nm:float=.0008
    gravity_comp:float=.9

    @classmethod
    def sample(cls,rng):
        return cls(cable_stiffness=float(rng.uniform(1900,2900)),cable_damping=float(rng.uniform(1.4,2.2)),
            preload_N=float(rng.uniform(2.2,2.8)),inertia=float(rng.uniform(4.8e-6,7.2e-6)),
            motor_stall_Nm=float(rng.uniform(.115,.145)),motor_no_load_rads=float(rng.uniform(65,85)),
            joint_friction_Nm=float(rng.uniform(.0005,.0011)),gravity_comp=float(rng.uniform(.85,.95)))

class CableStiffnessEstimator:
    """Per-cable effective stiffness inferred from measured encoders/tension.

    A known nominal zero-length reference is assumed; machine homing and
    calibration must establish that reference. Reject dynamic/slack samples
    and large wrist pitch where uncertain routing biases the estimate.
    """
    def __init__(self,count,nominal):
        self.value=np.full(count,nominal,dtype=float)
        self.variance=np.zeros(count)
        self.samples=np.zeros(count,dtype=int)
    def update(self,extension,rate,tension,pitch,dt,mask,damping=1.8):
        valid=(np.asarray(mask)&(extension>.00065)&(tension>1.5)&
               (np.abs(rate)<.003)&(abs(pitch)<.035))
        observed=np.divide(tension-damping*rate,extension,out=self.value.copy(),where=extension>.00065)
        valid&=(observed>1450.)&(observed<3600.)&np.isfinite(observed)
        residual=np.clip(observed-self.value,-600.,600.)
        a=1.-np.exp(-dt/.085)
        self.value[valid]=np.clip(self.value[valid]+a*residual[valid],1700.,3200.)
        self.variance[valid]=(1.-a)*self.variance[valid]+a*residual[valid]**2
        self.samples[valid]+=1
        return self.value

def digit_names(d):
    return THUMB_JOINTS if d==0 else ('splay',*JOINTS)

def drive_specs(driven,pitch,params):
    specs=[(f'{d}_{j}',f'finger_{d}_{j}_hinge',params.joint_radius) for d in driven for j in digit_names(d)]
    if pitch:specs.append(('wrist_pitch','wrist_pitch',params.wrist_pitch_radius))
    return specs

def wrist_route(tag,params,pitch):
    # Opposed guide routes around transverse wrist hinge. Parameterized
    # moment arms are hypotheses, not measured cable routing.
    if not pitch or tag=='wrist_pitch':return 0.
    return params.wrist_route_radius*(.65 if ('splay' in tag or 'opposition' in tag or 'roll' in tag) else 1.)

def augment_spools(xml,keys,digits,opposed,driven,params,pitch=False):
    r=ET.fromstring(augment_tendon(xml,keys,digits,opposed));world=r.find('worldbody');t=r.find('tendon');act=r.find('actuator')
    if pitch:
        palm=next(b for b in r.iter('body') if b.get('name')=='moving_palm')
        palm.insert(1,ET.Element('joint',name='wrist_pitch',type='hinge',axis='1 0 0',range='-.50 .50',damping='.015',armature='.00015'))
        ET.SubElement(act,'position',name='wrist_pitch_target',joint='wrist_pitch',kp='3.0',kv='.12',ctrlrange='-.50 .50',forcerange='-.25 .25')
    for tag,hinge,radius in drive_specs(driven,pitch,params):
        for side,sign in [('a',1.),('b',-1.)]:
            name=f'cable_{tag}_{side}';sp=f'spool_{tag}_{side}'
            body=ET.SubElement(world,'body',name=sp,pos='0 0 .3')
            ET.SubElement(body,'inertial',pos='0 0 0',mass='.008',diaginertia=' '.join([str(params.inertia)]*3))
            ET.SubElement(body,'joint',name=sp,type='hinge',axis='0 0 1',range=f'{-params.spool_limit} {params.spool_limit}',damping='.00008',frictionloss='.00035')
            route=ET.SubElement(t,'fixed',name=name)
            ET.SubElement(route,'joint',joint=hinge,coef=str(sign*radius))
            wrist_r=wrist_route(tag,params,pitch)
            if wrist_r:ET.SubElement(route,'joint',joint='wrist_pitch',coef=str(sign*wrist_r))
            ET.SubElement(route,'joint',joint=sp,coef=str(params.spool_radius))
            ET.SubElement(act,'motor',name='pull_'+name,tendon=name,ctrlrange=f'{-params.max_tension_N} 0',forcerange=f'{-params.max_tension_N} 0')
            vmax=params.motor_stall_Nm
            ET.SubElement(act,'motor',name='drive_'+sp,joint=sp,ctrlrange=f'{-vmax} {vmax}',forcerange=f'{-vmax} {vmax}')
    return ET.tostring(r,encoding='unicode')

class SpoolTendonPiano(TendonPiano):
    def __init__(self,params=PianoKeyParams(),*,roll_net,driven=(1,),spool=SpoolParams(),depth_margin_mm=0.,pitch=False,thumb_margin_mm=None,thumb_force_ff=0.,payout_compensation=False,payout_gain=1.,pitch_reaction_gain=0.,pitch_reaction_filter=0.,reaction_cross_only=False,spool_velocity_ff=0.,thumb_tension_gain=0.,estimate_stiffness=False):
        self.drive_enabled=False;self.spool=spool;self.driven=tuple(driven);self.depth_margin_mm=depth_margin_mm;self.thumb_margin_mm=thumb_margin_mm;self.thumb_force_ff=thumb_force_ff;self.payout_compensation=bool(payout_compensation);self.payout_gain=float(payout_gain);self.pitch_reaction_gain=float(pitch_reaction_gain);self.pitch_reaction_filter=float(pitch_reaction_filter);self.reaction_cross_only=bool(reaction_cross_only);self.reaction_mode_requested=False;self.reaction_mode_delayed=False;self.reaction_mode_blend=0.;self.reaction_active_ticks=0;self.filtered_pitch_reaction=0.;self.max_pitch_reaction_correction_Nm=0.;self.spool_velocity_ff=float(spool_velocity_ff);self.active_control=None;self.filtered_key_force=0.;self.pitch_enabled=bool(pitch);self.thumb_tension_gain=float(thumb_tension_gain);self.max_thumb_tension_correction=0.;self.estimate_stiffness=bool(estimate_stiffness);self.stiffness_estimator=None
        super().__init__(params,roll_net=roll_net,augment_fn=lambda xml,keys:augment_spools(xml,keys,FINGERS,True,self.driven,spool,pitch))
        qidx=[int(q) for d in self.driven for q in self.fq[d]]
        vidx=[int(v) for d in self.driven for v in self.fv[d]]
        proxy=[int(a) for d in self.driven for a in self.fa[d]]
        if pitch:
            j=self.model.joint('wrist_pitch').id;self.pitch_q=int(self.model.jnt_qposadr[j]);self.pitch_v=int(self.model.jnt_dofadr[j])
            self.pitch_proxy=int(self.model.actuator('wrist_pitch_target').id)
            qidx.append(self.pitch_q);vidx.append(self.pitch_v);proxy.append(self.pitch_proxy)
            self.model.body_gravcomp[self.palm_body]=spool.gravity_comp
        if not qidx:raise ValueError('select a tendon-driven finger or pitch')
        self.driven_q=np.array(qidx,int);self.driven_v=np.array(vidx,int);self.proxy=np.array(proxy,int)
        self.tids=[];self.pulls=[];self.motors=[];self.spq=[];self.spv=[];moments=[];routes=[]
        for tag,_,radius in drive_specs(self.driven,pitch,spool):
            for side,sign in [('a',1.),('b',-1.)]:
                name=f'cable_{tag}_{side}';sp=f'spool_{tag}_{side}'
                self.tids.append(self.model.tendon(name).id)
                self.pulls.append(self.model.actuator('pull_'+name).id)
                self.motors.append(self.model.actuator('drive_'+sp).id)
                self.spq.append(int(self.model.joint(sp).qposadr[0]))
                self.spv.append(int(self.model.joint(sp).dofadr[0]))
                moments.append(sign*radius);routes.append(sign*wrist_route(tag,spool,pitch))
        for k in ('tids','pulls','motors','spq','spv'):setattr(self,k,np.array(getattr(self,k),int))
        self.cable_moment=np.array(moments,float);self.wrist_route=np.array(routes,float)
        self.thumb_cable_mask=np.repeat(np.isin(self.driven_q,self.fq[0]),2) if 0 in self.driven else np.zeros(len(self.spq),dtype=bool)
        self.kp=self.model.actuator_gainprm[self.proxy,0].copy()*spool.joint_kp_scale
        self.kd=-self.model.actuator_biasprm[self.proxy,2].copy()*spool.joint_kd_scale
        if pitch and spool.pitch_kp_scale is not None:self.kp[-1]=self.model.actuator_gainprm[self.pitch_proxy,0]*spool.pitch_kp_scale
        if pitch and spool.pitch_kd_scale is not None:self.kd[-1]=-self.model.actuator_biasprm[self.pitch_proxy,2]*spool.pitch_kd_scale
        self.tau_cap=self.model.actuator_forcerange[self.proxy,1].copy()
        self.model.dof_frictionloss[self.driven_v]+=spool.joint_friction_Nm
        for d in self.driven:
            for body in self.links[d]:self.model.body_gravcomp[body]=spool.gravity_comp

    def set_pitch(self,rad):
        if not self.pitch_enabled or abs(rad)>.50:raise ValueError("wrist pitch unavailable/out of range")
        self.data.ctrl[self.pitch_proxy]=rad

    def set_active_control(self,d,n):
        self.active_control=(d,n) if d is not None else None

    def depth_compensation(self,d):
        return .001*(self.thumb_margin_mm if d==0 and self.thumb_margin_mm is not None else self.depth_margin_mm) if d in self.driven else 0.

    def reset_metrics(self):
        self.min_tension=float('inf');self.max_tension=0.;self.max_proxy_force=0.;self.torque_mismatch=0.
        self.max_motor_torque=0.;self.max_spool_speed=0.;self.max_spool_travel=0.;self.spool_limit_samples=0
        self.saturation_samples=0;self.slack_samples=0;self.energy=0.;self.tendon_rows=[]

    def start_realism(self):
        """Enable as new plant after kinematic initialization, no state resets thereafter."""
        s=self.spool;d=self.data
        self.model.actuator_gainprm[self.proxy,:]=0;self.model.actuator_biasprm[self.proxy,:]=0
        initial_pitch=float(d.qpos[self.pitch_q]) if self.pitch_enabled else 0.
        d.qpos[self.spq]=(s.preload_N/s.cable_stiffness-self.cable_moment*np.repeat(d.qpos[self.driven_q],2)-self.wrist_route*initial_pitch)/s.spool_radius
        d.qvel[self.spv]=0.;d.ctrl[self.pulls]=-s.preload_N;d.ctrl[self.motors]=s.preload_N*s.spool_radius
        mujoco.mj_forward(self.model,d);self.reset_metrics();self.drive_enabled=True

    def drive_observation(self):
        d=self.data
        return dict(q=d.qpos[self.driven_q],v=d.qvel[self.driven_v],spq=d.qpos[self.spq],spv=d.qvel[self.spv],
            pitch=float(d.qpos[self.pitch_q]) if self.pitch_enabled else 0.,tension=np.maximum(0.,-d.actuator_force[self.pulls]),kinematics=d,force=self._contact)

    def constrain_motor_command(self,motor):
        return motor

    def control_parameters(self):
        return self.spool,self.wrist_route

    def step(self,*args,**kwargs):
        if not self.drive_enabled:return super().step(*args,**kwargs)
        s=self.spool;d=self.data;cs,control_route=self.control_parameters()
        obs=self.drive_observation();q=obs["q"];v=obs["v"];target=d.ctrl[self.proxy]
        # Joint-side PD requests a differential tension; it applies no torque.
        requested=self.kp*(target-q)-self.kd*v
        if self.thumb_force_ff and self.active_control is not None and self.active_control[0]==0 and 0 in self.driven:
            digit,n=self.active_control
            # Load compensation from actual key force and fingertip Jacobian.
            # This is a REQUEST for differential cable tension; actual torque
            # still passes through spool motor, spring and unilateral cable.
            f=min(.9,max(0.,obs["force"][n]))
            self.filtered_key_force+=(f-self.filtered_key_force)*(1-np.exp(-self.dt/.008))
            jac=np.zeros((3,self.model.nv));mujoco.mj_jacSite(self.model,obs["kinematics"],jac,None,self.tip[digit])
            load=-jac[2,self.driven_v]*self.filtered_key_force*self.thumb_force_ff
            mask=np.isin(self.driven_v,self.fv[0])
            if self.pitch_enabled:mask|=self.driven_v==self.pitch_v
            requested+=load*mask
        else:self.filtered_key_force=0.
        if self.pitch_enabled and self.pitch_reaction_gain:
            # The finger cable reaction adds real pitch torque. Compensate
            # from estimated cable tension, not from a direct joint force.
            reaction=float(control_route@obs['tension'])
            if self.pitch_reaction_filter>0.:
                self.filtered_pitch_reaction+=(reaction-self.filtered_pitch_reaction)*(1-np.exp(-self.dt/self.pitch_reaction_filter))
                correction=float(np.clip(self.pitch_reaction_gain*self.filtered_pitch_reaction,-.020,.020))
            else:correction=self.pitch_reaction_gain*reaction
            if self.reaction_cross_only:
                self.reaction_mode_blend+=(float(self.reaction_mode_delayed)-self.reaction_mode_blend)*(1-np.exp(-self.dt/.006))
                correction*=self.reaction_mode_blend
                self.reaction_active_ticks+=int(self.reaction_mode_delayed)
            self.max_pitch_reaction_correction_Nm=max(self.max_pitch_reaction_correction_Nm,abs(correction))
            requested[-1]+=correction
        requested=np.clip(requested,-self.tau_cap,self.tau_cap)
        pair=np.column_stack((cs.preload_N+np.maximum(0.,-requested/np.abs(self.cable_moment[::2])),
                              cs.preload_N+np.maximum(0.,requested/np.abs(self.cable_moment[::2])))).ravel()
        pair=np.clip(pair,0.,cs.max_tension_N)
        length=d.ten_length[self.tids];speed=d.ten_velocity[self.tids]
        unclipped=s.cable_stiffness*length+s.cable_damping*speed
        tension=np.clip(unclipped,0.,s.max_tension_N)
        # Cable force acts on BOTH physical hinges through the fixed tendon.
        d.ctrl[self.pulls]=-tension
        payout=self.payout_gain*control_route*obs['pitch'] if self.payout_compensation else 0.
        control_stiffness=cs.cable_stiffness
        if self.estimate_stiffness:
            if self.stiffness_estimator is None:
                self.stiffness_estimator=CableStiffnessEstimator(len(self.spq),cs.cable_stiffness)
            # Only delivered encoder samples, nominal geometry and measured
            # tension, not d.ten_length, d.ten_velocity, or actual s.
            extension=cs.spool_radius*obs['spq']+self.cable_moment*np.repeat(q,2)+control_route*obs['pitch']
            rate=cs.spool_radius*obs['spv']+self.cable_moment*np.repeat(v,2)+control_route*(v[-1] if self.pitch_enabled else 0.)
            control_stiffness=self.stiffness_estimator.update(extension,rate,obs['tension'],obs['pitch'],self.dt,self.thumb_cable_mask,cs.cable_damping)
        desire_spool=(pair/control_stiffness-self.cable_moment*np.repeat(q,2)-payout)/cs.spool_radius
        if self.thumb_tension_gain and 0 in self.driven:
            # Correct differences between requested and independently measured
            # cable tension; do not inspect hidden stiffness or actual key
            # state. Clamp additional takeup to 0.6 mm (0.12 rad at 5mm).
            correction=np.clip(self.thumb_tension_gain*(pair-obs['tension'])/(control_stiffness*cs.spool_radius),-.12,.12)*self.thumb_cable_mask
            desire_spool+=correction
            self.max_thumb_tension_correction=max(self.max_thumb_tension_correction,float(np.max(np.abs(correction))))
        w=obs['spv'];position=obs['spq']
        motor=cs.spool_radius*pair+cs.spool_kp*(desire_spool-position)-cs.spool_kd*w
        if self.spool_velocity_ff:
            wrist_rate=v[-1] if self.pitch_enabled and self.payout_compensation else 0.
            payout_velocity=-(self.cable_moment*np.repeat(v,2)+self.payout_gain*control_route*wrist_rate)/cs.spool_radius
            motor+=cs.spool_kd*self.spool_velocity_ff*np.clip(payout_velocity,-cs.motor_no_load_rads,cs.motor_no_load_rads)
        # Motor torque-speed envelope, full opposite-direction braking torque.
        physical_w=d.qvel[self.spv]
        avail=s.motor_stall_Nm*np.clip(1.-np.abs(physical_w)/s.motor_no_load_rads,0.,1.)
        motor=np.clip(motor,np.where(physical_w<0,-avail,-s.motor_stall_Nm),np.where(physical_w>0,avail,s.motor_stall_Nm))
        d.ctrl[self.motors]=self.constrain_motor_command(motor)
        self.slack_samples+=int(np.count_nonzero(tension<=1e-7));self.saturation_samples+=int(np.count_nonzero(unclipped>s.max_tension_N))
        events=super().step(*args,**kwargs)
        actual=-d.actuator_force[self.pulls]
        predicted=(-self.cable_moment*actual).reshape(-1,2).sum(axis=1)
        if self.pitch_enabled:predicted[-1]-=float(self.wrist_route@actual)
        self.torque_mismatch=max(self.torque_mismatch,float(np.max(np.abs(predicted-d.qfrc_actuator[self.driven_v]))))
        self.max_proxy_force=max(self.max_proxy_force,float(np.max(np.abs(d.actuator_force[self.proxy]))))
        self.min_tension=min(self.min_tension,float(np.min(actual)));self.max_tension=max(self.max_tension,float(np.max(actual)))
        self.max_motor_torque=max(self.max_motor_torque,float(np.max(np.abs(d.actuator_force[self.motors]))))
        self.max_spool_speed=max(self.max_spool_speed,float(np.max(np.abs(d.qvel[self.spv]))));self.max_spool_travel=max(self.max_spool_travel,float(np.max(np.abs(d.qpos[self.spq]))))
        self.spool_limit_samples+=int(np.count_nonzero(np.abs(d.qpos[self.spq])>=s.spool_limit-.001))
        self.energy+=float(np.sum(np.abs(d.actuator_force[self.motors]*d.qvel[self.spv])))*self.dt
        if round(d.time/self.dt)%20==0 or events:
            self.tendon_rows.append(dict(t=float(d.time),q=d.qpos[self.driven_q].tolist(),target=d.ctrl[self.proxy].tolist(),spool=d.qpos[self.spq].tolist(),spool_speed=d.qvel[self.spv].tolist(),length=d.ten_length[self.tids].tolist(),target_tension=pair.tolist(),actual_tension=actual.tolist(),motor_torque=d.actuator_force[self.motors].tolist(),joint_torque=d.qfrc_actuator[self.driven_v].tolist(),events=events))
        return events

    def drive_report(self):
        return dict(params=asdict(self.spool),estimate_stiffness=self.estimate_stiffness,estimated_thumb_stiffness_N_m=None if self.stiffness_estimator is None else self.stiffness_estimator.value[self.thumb_cable_mask].tolist(),estimated_thumb_stiffness_residual_N_m=None if self.stiffness_estimator is None else np.sqrt(self.stiffness_estimator.variance[self.thumb_cable_mask]).tolist(),stiffness_samples=None if self.stiffness_estimator is None else self.stiffness_estimator.samples[self.thumb_cable_mask].tolist(),driven=self.driven,pitch_enabled=self.pitch_enabled,payout_compensation=self.payout_compensation,payout_gain=self.payout_gain,pitch_reaction_gain=self.pitch_reaction_gain,pitch_reaction_filter=self.pitch_reaction_filter,reaction_cross_only=self.reaction_cross_only,reaction_active_ticks=self.reaction_active_ticks,max_pitch_reaction_correction_Nm=self.max_pitch_reaction_correction_Nm,spool_velocity_ff=self.spool_velocity_ff,thumb_tension_gain=self.thumb_tension_gain,max_thumb_tension_correction_rad=self.max_thumb_tension_correction,max_wrist_route_radius_m=float(np.max(np.abs(self.wrist_route))),physical_spools=len(self.spq),pull_only_tendons=len(self.pulls),
            min_tension_N=self.min_tension,max_tension_N=self.max_tension,max_proxy_force=self.max_proxy_force,
            tendon_torque_max_error_Nm=self.torque_mismatch,max_motor_torque_Nm=self.max_motor_torque,
            max_spool_speed_rads=self.max_spool_speed,max_spool_travel_rad=self.max_spool_travel,
            spool_limit_samples=self.spool_limit_samples,slack_samples=self.slack_samples,tension_saturation_samples=self.saturation_samples,
            motor_mechanical_energy_J=self.energy)
