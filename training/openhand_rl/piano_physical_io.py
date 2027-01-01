"""R4 experimental interface: delayed measurements and nominal CAD, no live plant in planner.

Plant state and exact contacts remain outside the high-level controller. The
low-level drive uses nominal controller parameters and measured encoder/force
feedback. Physical simulator dynamics/limits still use actual parameters.
This is a simulation interface, not proof that the assumed sensors exist.
"""
from __future__ import annotations
from dataclasses import dataclass,replace
import math
import numpy as np
import mujoco
from .piano import PianoKeyParams,_dip_angle
from .piano_p4 import ORIGIN,FINGERS
from .piano_scale_bridge import Bridge
from .piano_spool_realism import RealisticSpoolPiano
from .piano_spool_tendon import SpoolParams

@dataclass(frozen=True)
class SensorFrame:
    number:int
    t:float
    sample_t:float
    joint_q:np.ndarray
    joint_v:np.ndarray
    carriage_q:np.ndarray
    carriage_v:np.ndarray
    spool_q:np.ndarray
    spool_v:np.ndarray
    roll_q:float
    roll_v:float
    depth:dict
    velocity:dict
    force:dict
    tension:np.ndarray
    roll_tension:np.ndarray

class PhysicalPlant(RealisticSpoolPiano):
    """Hardware-side transport, measurement and dynamics. No controller gets self."""
    def __init__(self,*args,controller_spool=SpoolParams(),**kwargs):
        self.controller_spool=controller_spool
        super().__init__(*args,**kwargs)
        from .piano_spool_tendon import drive_specs,wrist_route
        self.controller_route=np.array([sign*wrist_route(tag,controller_spool,self.pitch_enabled)
          for tag,_,_ in drive_specs(self.driven,self.pitch_enabled,controller_spool) for sign in (1.,-1.)])
    def control_parameters(self):
        return self.controller_spool,self.controller_route
    def _snapshot(self):
        s=super()._snapshot()
        s['sample_t']=float(self.data.time)
        s['roll_tension']=np.maximum(0.,-self.data.actuator_force[self.roll_act]+self.rng.normal(0,.02,2))
        # Never supply hidden key states to FK, only measured depth/velocity.
        for n in self.notes:
            key=self.geometry[n];q=_dip_angle(key,min(.010,s['depth'][n]))
            s['qpos'][self.qaddr[n]]=q
            s['qvel'][self.daddr[n]]=s['velocity'][n]/max(.001,key.lever_m*math.cos(q)+key.point_z_m*math.sin(q))
        return s
    def roll_observation(self):
        if not self.transport_active:return super().roll_observation()
        idx=max(0,len(self.sensor_fifo)-1-int(round(self.supply.local_encoder_delay_ms/(1000*self.dt))))
        s=self.sensor_fifo[idx];_,k=self._estimate()
        return float(s['qpos'][self.roll_q]),float(s['qvel'][self.roll_v]),self.moment(k),s['roll_tension'].copy()
    def set_reaction_mode(self,enabled):
        if type(enabled) is not bool:raise ValueError('invalid crossover mode')
        self.reaction_mode_requested=enabled
    def sensor_frame(self):
        """Copy only explicit permitted channels from delayed sampled frame."""
        s=self.sensor_fifo[0];q=s['qpos'];v=s['qvel']
        return SensorFrame(s['number'],float(self.data.time),s['sample_t'],
          q[self.driven_q].copy(),v[self.driven_v].copy(),q[self.pq].copy(),v[self.pv].copy(),q[self.spq].copy(),v[self.spv].copy(),
          float(q[self.roll_q]),float(v[self.roll_v]),dict(s['depth']),dict(s['velocity']),dict(s['force']),s['tension'].copy(),s['roll_tension'].copy())

class EstimatedPiano(RealisticSpoolPiano):
    """Independent nominal CAD plus estimated MjData. No live plant attributes.
    It must never call step() after construction. Command callback is the port.
    """
    def __init__(self,roll_net,spool,command,margin,thumb_margin):
        self._command=None
        super().__init__(PianoKeyParams(),roll_net=roll_net,spool=spool,driven=FINGERS,pitch=True,
                         depth_margin_mm=margin,thumb_margin_mm=thumb_margin)
        self._command=command
        self.transport_active=True
        self._pressed={n:False for n in self.notes};self.events=[]
        self.received=None;self.range_clip_count=0;self.max_range_clip=0.
    def step(self,*args,**kwargs):
        if self._command is not None:raise RuntimeError('estimated model cannot advance physics')
        return super().step(*args,**kwargs)
    def ingest(self,frame:SensorFrame):
        if not (np.isfinite(frame.t) and np.isfinite(frame.sample_t) and frame.sample_t<=frame.t+1e-9):
            raise ValueError('invalid/future sensor timestamp')
        if self.received is not None and (frame.t<self.received.t-1e-9 or frame.sample_t<self.received.sample_t-1e-9):
            raise ValueError('out-of-order sensor frame')
        for value,shape in ((frame.joint_q,(len(self.driven_q),)),(frame.joint_v,(len(self.driven_v),)),
            (frame.carriage_q,(4,)),(frame.carriage_v,(4,)),(frame.spool_q,(len(self.spq),)),(frame.spool_v,(len(self.spv),)),
            (frame.tension,(len(self.spq),)),(frame.roll_tension,(2,)),([frame.roll_q,frame.roll_v],(2,))):
            if np.shape(value)!=shape or not np.isfinite(value).all():raise ValueError('invalid physical sensor channel')
        for values in (frame.depth,frame.velocity,frame.force):
            if set(values)!=set(self.notes) or not np.isfinite(list(values.values())).all():raise ValueError('invalid key sensor channel')
        q=self.data.qpos;v=self.data.qvel
        q[self.driven_q]=frame.joint_q;v[self.driven_v]=frame.joint_v
        q[self.pq]=frame.carriage_q;v[self.pv]=frame.carriage_v
        q[self.spq]=frame.spool_q;v[self.spv]=frame.spool_v
        q[self.roll_q]=frame.roll_q;v[self.roll_v]=frame.roll_v
        for n in self.notes:
            key=self.geometry[n];angle=_dip_angle(key,min(.010,frame.depth[n]))
            q[self.qaddr[n]]=angle
            v[self.daddr[n]]=frame.velocity[n]/max(.001,key.lever_m*math.cos(angle)+key.point_z_m*math.sin(angle))
            # Hypothetical key position sensors; event comes from thresholded
            # delayed measurement, not from physical plant's event list.
            pressed=self._pressed[n]
            if not pressed and frame.depth[n]>=.0075:self._pressed[n]=True
            elif pressed and frame.depth[n]<=.003:self._pressed[n]=False
            if pressed!=self._pressed[n]:
                self.events.append(dict(midi=n,type='key_on' if self._pressed[n] else 'key_off',time_s=frame.t))
        self._contact=dict(frame.force);self.received=frame
        self.data.time=frame.t
        # Nominal kinematics, not actual contact simulation and not actual FK.
        mujoco.mj_kinematics(self.model,self.data);mujoco.mj_comPos(self.model,self.data)
        self.sensor_fifo.clear()
        self.sensor_fifo.append(dict(number=frame.number,qpos=q.copy(),qvel=v.copy(),force=dict(frame.force),depth=dict(frame.depth),velocity=dict(frame.velocity),tension=frame.tension.copy()))
    def depth_m(self,n):
        if getattr(self,'received',None) is not None:return self.received.depth[n]
        return super().depth_m(n)
    def velocity_m_s(self,n):
        if getattr(self,'received',None) is not None:return self.received.velocity[n]
        return super().velocity_m_s(n)
    def _checked(self,ids,value):
        value=np.asarray(value,float)
        lo,hi=self.model.actuator_ctrlrange[ids].T
        if value.shape!=lo.shape or not np.isfinite(value).all():
            raise ValueError('invalid actuator command dimension/value')
        bounded=np.clip(value,lo,hi)
        error=float(np.max(np.abs(value-bounded)))
        # Permit a measured start posture within small encoder/soft-stop
        # tolerance to become a bounded command; never send out-of-range.
        # Carriage XYZ will use the same numeric tolerance in metres, and
        # is separately rejected below if >0.3 mm.
        tolerances=np.full_like(value,.003)
        if list(ids)==list(self.pa):tolerances[:3]=.0003
        if np.any(np.abs(value-bounded)>tolerances+1e-9):
            raise ValueError(f'physical I/O actuator command outside declared range: {value.tolist()}')
        if error>1e-9:
            self.range_clip_count+=1;self.max_range_clip=max(self.max_range_clip,error)
        return bounded
    def set_digit(self,d,q):
        if self._command is None:return super().set_digit(d,q)
        if d not in FINGERS:raise ValueError('unknown digit')
        q=self._checked(self.fa[d],q)
        self._command('digit',d,q.copy());self.data.ctrl[self.fa[d]]=q
    def set_palm(self,pose):
        if self._command is None:return super().set_palm(pose)
        q=self._checked(self.pa,np.asarray(pose)-ORIGIN)
        self._command('palm',q+ORIGIN);self.data.ctrl[self.pa]=q
    def set_pitch(self,rad):
        if self._command is None:return super().set_pitch(rad)
        q=self._checked([self.pitch_proxy],[rad])
        self._command('pitch',float(q[0]));self.data.ctrl[self.pitch_proxy]=q[0]
    def set_active_control(self,d,n):
        if self._command is None:return super().set_active_control(d,n)
        if (d is None and n is not None) or (d is not None and (d not in FINGERS or n not in self.notes)):
            raise ValueError('invalid desired digit/note')
        self._command('assignment',d,n)
    def set_reaction_mode(self,enabled):
        if type(enabled) is not bool:raise ValueError('invalid crossover mode')
        self._command('reaction_mode',enabled)
    def inverse(self,d,target,pose=None):
        # R3 estimated FK projection; nominal independent kinematic model.
        return super().inverse(d,target,pose)

class StrictBridge(Bridge):
    """Receives only nominal CAD and physical port, no plant or truthful trace."""
    def step(self):
        if getattr(self.p,"reaction_cross_only",False):self.p.set_reaction_mode(self.phase=="cross")
        self.p.ingest(self.advance(self.phase,dict(self.assign)))

def strict_run(evaluator,nominal_spool,margin,thumb_margin,thumb_guard=False,clearance_guard=False,approach_guard=False,f_release_clearance_mm=0.,recovery_brake=0.,recovery_brake_horizon=.018,recovery_brake_cap_mm=3.,recovery_palm_brake=0.,predictive_handoff=False,handoff_advance=0.,cross_thumb_brake=0.,cross_pitch_brake=0.,inactive_prep=False,cross_pitch_residual=0.,inactive_index_prep=0.,recovery_pitch_residual=0.,trajectory_handoff=False,reaction_cross_only=False,**run_args):
    # Truth is retained by runner/evaluator, not stored on controller. The
    # closure is a transport adapter rather than a policy-visible observation.
    plant=evaluator.p
    def command(kind,*values):
        methods={'digit':plant.set_digit,'palm':plant.set_palm,'pitch':plant.set_pitch,'assignment':plant.set_active_control,'reaction_mode':plant.set_reaction_mode}
        if kind not in methods:raise ValueError('unknown physical command')
        methods[kind](*values)
    def advance(phase,assign):
        evaluator.phase=phase;evaluator.assign=assign
        evaluator.step()
        return plant.sensor_frame()
    controller=object.__new__(StrictBridge)
    # Copy setup references/parameters only; never give true trace, actual
    # faults, cross observations or raw live p to controller.
    excluded={'p','trace','cross','wrong','nonpad','inter','breach','peak','collisions','contact_faults'}
    controller.__dict__.update({k:v for k,v in evaluator.__dict__.items() if k not in excluded})
    controller.p=EstimatedPiano(plant.roll_net,nominal_spool,command,margin,thumb_margin)
    controller.p.reaction_cross_only=bool(reaction_cross_only);controller.p.cross_pitch_residual=float(cross_pitch_residual);controller.p.cross_pitch_residual_count=0;controller.p.cross_pitch_residual_max_rad=0.;controller.p.trajectory_handoff=bool(trajectory_handoff);controller.p.trajectory_attempts=0;controller.p.trajectory_accepts=0;controller.p.trajectory_cross_accepts=0;controller.p.trajectory_recovery_accepts=0;controller.p.recovery_pitch_residual=float(recovery_pitch_residual);controller.p.recovery_pitch_residual_count=0;controller.p.recovery_pitch_residual_max_rad=0.;controller.p.inactive_index_prep=float(inactive_index_prep);controller.p.inactive_index_prep_accepts=0;controller.p.inactive_index_prep_rejects=0;controller.p.inactive_prep=bool(inactive_prep);controller.p.inactive_prep_accepts=0;controller.p.inactive_prep_rejects=0;controller.p.cross_pitch_brake=float(cross_pitch_brake);controller.p.cross_pitch_brake_count=0;controller.p.cross_pitch_brake_max_rad=0.;controller.p.cross_thumb_brake=float(cross_thumb_brake);controller.p.cross_thumb_brake_count=0;controller.p.cross_thumb_brake_max_m=0.;controller.p.thumb_guard=thumb_guard;controller.p.approach_guard=bool(approach_guard);controller.p.f_release_clearance_mm=float(f_release_clearance_mm);controller.p.recovery_brake=float(recovery_brake);controller.p.recovery_brake_horizon=float(recovery_brake_horizon);controller.p.recovery_brake_cap_mm=float(recovery_brake_cap_mm);controller.p.recovery_palm_brake=float(recovery_palm_brake);controller.p.recovery_palm_brake_count=0;controller.p.recovery_palm_brake_max_m=0.;controller.p.recovery_brake_count=0;controller.p.recovery_brake_max_m=0.;controller.p.predictive_handoff=bool(predictive_handoff);controller.p.handoff_advance=float(handoff_advance);controller.p.advanced_handoff_count=0;controller.p.predictive_attempts=0;controller.p.predictive_accepts=0;controller.p.predictive_recovery_accepts=0
    controller.p.clearance_guard=bool(clearance_guard);controller.p.clearance_guard_count=0;controller.p.min_predicted_clearance=float("inf")
    controller.advance=advance
    controller.p.ingest(plant.sensor_frame())
    controller.execute(**run_args)
    # Controller metadata one-way into truth evaluation, no truth feedback.
    for k in ('cues','beats','moves','coord_trace','failed','phase'):
        setattr(evaluator,k,getattr(controller,k))
    result=evaluator.evaluate(sequence=run_args.get('sequence',False))
    result['io_contract']=dict(schema='openhand.physical_io.v0.1',strict_high_level=True,
        reaction_cross_only=bool(reaction_cross_only),cross_pitch_residual=float(cross_pitch_residual),cross_pitch_residual_count=controller.p.cross_pitch_residual_count,cross_pitch_residual_max_rad=controller.p.cross_pitch_residual_max_rad,trajectory_handoff=bool(trajectory_handoff),trajectory_attempts=controller.p.trajectory_attempts,trajectory_accepts=controller.p.trajectory_accepts,trajectory_cross_accepts=controller.p.trajectory_cross_accepts,trajectory_recovery_accepts=controller.p.trajectory_recovery_accepts,recovery_pitch_residual=float(recovery_pitch_residual),recovery_pitch_residual_count=controller.p.recovery_pitch_residual_count,recovery_pitch_residual_max_rad=controller.p.recovery_pitch_residual_max_rad,inactive_index_prep=float(inactive_index_prep),inactive_index_prep_accepts=controller.p.inactive_index_prep_accepts,inactive_index_prep_rejects=controller.p.inactive_index_prep_rejects,inactive_prep=bool(inactive_prep),inactive_prep_accepts=controller.p.inactive_prep_accepts,inactive_prep_rejects=controller.p.inactive_prep_rejects,cross_pitch_brake=float(cross_pitch_brake),cross_pitch_brake_count=controller.p.cross_pitch_brake_count,cross_pitch_brake_max_rad=controller.p.cross_pitch_brake_max_rad,cross_thumb_brake=float(cross_thumb_brake),cross_thumb_brake_count=controller.p.cross_thumb_brake_count,cross_thumb_brake_max_m=controller.p.cross_thumb_brake_max_m,estimated_key_events=len(controller.p.events),estimated_model_independent=True,thumb_guard=bool(thumb_guard),approach_guard=bool(approach_guard),f_release_clearance_mm=float(f_release_clearance_mm),recovery_brake=float(recovery_brake),recovery_brake_horizon=float(recovery_brake_horizon),recovery_brake_cap_mm=float(recovery_brake_cap_mm),recovery_brake_count=controller.p.recovery_brake_count,recovery_palm_brake=float(recovery_palm_brake),recovery_palm_brake_count=controller.p.recovery_palm_brake_count,recovery_palm_brake_max_m=controller.p.recovery_palm_brake_max_m,recovery_brake_max_m=controller.p.recovery_brake_max_m,predictive_handoff=bool(predictive_handoff),handoff_advance=float(handoff_advance),advanced_handoff_count=controller.p.advanced_handoff_count,predictive_attempts=controller.p.predictive_attempts,predictive_accepts=controller.p.predictive_accepts,predictive_recovery_accepts=controller.p.predictive_recovery_accepts,clearance_guard=bool(clearance_guard),clearance_guard_count=controller.p.clearance_guard_count,min_predicted_clearance_m=None if not np.isfinite(controller.p.min_predicted_clearance) else controller.p.min_predicted_clearance,
        range_clip_count=controller.p.range_clip_count,max_range_clip=controller.p.max_range_clip,
        limitations=['sensor availability assumed','roll & carriage actuator surrogates','simulated initialized posture, not measured homing','contact safety truth evaluator only','no camera estimator','hardware parameter calibration pending'])
    return result
