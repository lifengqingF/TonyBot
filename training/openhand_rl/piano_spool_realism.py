"""R3: explicit spool model plus transport/sensing, carriage and estimated bus limits.

Cable dynamics always use actual plant state. Joint targets and motor controller
observations are delayed, noisy/quantized estimates; contacts remain physical.
All numerical profiles are hypotheses until measured on a physical prototype.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
from collections import deque
import numpy as np,mujoco,math
from .piano_spool_tendon import SpoolTendonPiano
from .piano_realism import Realism
from .piano_p4 import THUMB_OPPOSITION_LIMIT,SPLAY_LIMIT,thumb_ik,ik

@dataclass(frozen=True)
class SupplyLimits:
    bus_V:float=12.
    bus_W:float=18.
    torque_constant_Nm_A:float=.06
    phase_resistance_ohm:float=.8
    motor_efficiency:float=.72
    ambient_C:float=25.
    thermal_capacity_J_C:float=8.
    thermal_resistance_C_W:float=12.
    derate_C:float=60.
    cutoff_C:float=85.
    local_encoder_delay_ms:int=1
    @classmethod
    def sample(cls,rng):
        return cls(bus_W=float(rng.uniform(14,22)),torque_constant_Nm_A=float(rng.uniform(.05,.07)),
            phase_resistance_ohm=float(rng.uniform(.65,.95)),motor_efficiency=float(rng.uniform(.65,.80)))

class RealisticSpoolPiano(SpoolTendonPiano):
    def __init__(self,*args,profile=Realism(),supply=SupplyLimits(),seed=0,local_feedback=False,**kwargs):
        self.profile=profile;self.supply=supply;self.rng=np.random.default_rng(seed);self.transport_active=False;self.local_feedback=bool(local_feedback)
        super().__init__(*args,**kwargs)
        p=self.profile;m=self.model
        hand=[i for i in range(1,m.nbody) if m.body(i).name.startswith(('finger_','moving_palm','wrist_carriage'))]
        m.body_mass[hand]*=p.mass;m.body_inertia[hand]*=p.mass
        m.body_gravcomp[self.palm_body]=p.gravity_comp
        self.carriage_base=m.actuator_forcerange[self.pa].copy()*p.carriage_force
        m.actuator_forcerange[self.pa]=self.carriage_base
        self.carriage_speed=np.r_[np.full(3,p.carriage_speed_m_s),p.yaw_speed_rad_s]
        self.command_ids=np.r_[self.pa,self.proxy];self.encoder_ids=np.r_[self.driven_q,self.spq,self.roll_q,self.pq[3]]
        self.encoder_vel_ids=np.r_[self.driven_v,self.spv,self.roll_v,self.pv[3]]
        self.command_fifo=deque(maxlen=int(round(p.command_delay_ms/(1000*self.dt)))+1)
        self.sensor_fifo=deque(maxlen=int(round(p.sensor_delay_ms/(1000*self.dt)))+1)
        self.reaction_mode_fifo=deque([False]*self.command_fifo.maxlen,maxlen=self.command_fifo.maxlen)
        self.kinematic_probe=mujoco.MjData(m);self.snapshot_number=0;self.probe_number=-1
        self.temperature=np.full(len(self.motors),supply.ambient_C)
        self.max_bus_request=0.;self.max_bus_command=0.;self.max_bus_measured_est=0.;self.bus_limited_ticks=0;self.total_electrical_J=0.
        self.max_phase_current=0.;self.max_temp=supply.ambient_C;self.max_carriage_speed_ratio=0.;self.carriage_slew_samples=0;self.ik_projection_count=0;self.ik_projection_max_mm=0.
        mujoco.mj_setConst(m,self.data)

    def _snapshot(self):
        self.snapshot_number+=1;p=self.profile;d=self.data;z=d.qpos.copy();v=d.qvel.copy()
        # Noisy encoder samples stay internally consistent with estimated FK.
        z[self.encoder_ids]=np.round((z[self.encoder_ids]+self.rng.normal(0,p.encoder_noise_rad,len(self.encoder_ids)))/p.encoder_step_rad)*p.encoder_step_rad
        z[self.pq[:3]]+=self.rng.normal(0,p.pose_noise_m,3)
        v[self.encoder_vel_ids]+=self.rng.normal(0,.025,len(self.encoder_vel_ids))
        v[self.pv[:3]]+=self.rng.normal(0,.002,3)
        return dict(number=self.snapshot_number,qpos=z,qvel=v,force={n:max(0.,self._contact[n]+self.rng.normal(0,p.force_noise_N)) for n in self.notes},
                    depth={n:max(0.,self.depth_m(n)+self.rng.normal(0,p.pose_noise_m)) for n in self.notes},
                    velocity={n:self.velocity_m_s(n)+self.rng.normal(0,.002) for n in self.notes},
                    tension=np.maximum(0.,-d.actuator_force[self.pulls]+self.rng.normal(0,.02,len(self.pulls))))
    def start_realism(self):
        super().start_realism()
        initial=self.data.ctrl[self.command_ids].copy()
        self.carriage_filtered=initial[:4].copy();self.command_fifo.clear();self.sensor_fifo.clear();self.reaction_mode_fifo.clear();self.reaction_mode_fifo.extend([False]*self.command_fifo.maxlen)
        for _ in range(self.command_fifo.maxlen):self.command_fifo.append(initial.copy())
        s=self._snapshot()
        for _ in range(self.sensor_fifo.maxlen):self.sensor_fifo.append(s)
        self.transport_active=True

    def _estimate(self):
        s=self.sensor_fifo[0]
        if s['number']!=self.probe_number:
            probe=self.kinematic_probe
            probe.qpos[:]=s['qpos'];probe.qvel[:]=s['qvel']
            mujoco.mj_kinematics(self.model,probe);mujoco.mj_comPos(self.model,probe)
            self.probe_number=s['number']
        return s,self.kinematic_probe

    def drive_observation(self):
        if not self.transport_active:return super().drive_observation()
        s,k=self._estimate();q=s['qpos'];v=s['qvel']
        if self.local_feedback:
            # Realistic drive board local encoders run faster than high-level
            # perception/IK transport. Still sampled, delayed and quantized.
            idx=max(0,len(self.sensor_fifo)-1-int(round(self.supply.local_encoder_delay_ms/(1000*self.dt))))
            local=self.sensor_fifo[idx]
        else:local=s
        ql=local['qpos'];vl=local['qvel']
        return dict(q=ql[self.driven_q],v=vl[self.driven_v],spq=ql[self.spq],spv=vl[self.spv],
                    pitch=float(ql[self.pitch_q]) if self.pitch_enabled else 0.,tension=local['tension'],kinematics=k,force=s['force'])
    def measure(self,d,n):
        s,k=self._estimate() if self.transport_active else (self._snapshot(),self.data)
        return s['qpos'][self.flex_q[d]],s['qvel'][self.flex_v[d]],float(k.site_xpos[self.tip[d],2]),s['depth'][n],s['velocity'][n],s['force'][n]
    def inverse(self,d,target,pose=None):
        if not self.transport_active or pose is not None:return super().inverse(d,target,pose)
        _,k=self._estimate();R=k.xmat[self.palm_body].reshape(3,3);root=k.xpos[self.roots[d]]
        last=None
        # An estimated noisy root near a reach limit may make the requested
        # physical depth slightly infeasible. Project upward ONLY (same key
        # x/y) within a small bounded range; retain actual note acceptance.
        for dz in (0.,.0003,.0006,.0009,.0012,.0015):
            local=R.T@(np.asarray(target)+np.array([0.,0.,dz])-root)
            angle=math.atan2(-local[0],local[1]);distance=float(np.linalg.norm(local[:2]))
            try:
                if self.is_thumb(d):
                    if abs(angle)>THUMB_OPPOSITION_LIMIT:raise ValueError('estimated thumb opposition unreachable')
                    q=thumb_ik(distance,float(local[2]),0.);result=np.r_[angle,q[0],0.,q[1:]]
                else:
                    if abs(angle)>SPLAY_LIMIT:raise ValueError('estimated splay unreachable')
                    result=np.r_[angle,ik(distance,float(local[2]),base_y=0.,base_z=0.)]
                if dz:self.ik_projection_count+=1;self.ik_projection_max_mm=max(self.ik_projection_max_mm,dz*1000)
                return result
            except ValueError as e:last=e
        raise last

    def _electrical(self,torque,velocity):
        s=self.supply;current=np.abs(torque)/s.torque_constant_Nm_A
        copper=current**2*s.phase_resistance_ohm
        # No regeneration credit. Equivalent output-shaft torque constant is
        # hypothetical; mechanical and resistive contributions kept separate.
        draw=np.maximum(0.,torque*velocity)/s.motor_efficiency+copper
        return draw,current,copper
    def constrain_motor_command(self,motor):
        if not self.transport_active:return motor
        s=self.supply;w=self.data.qvel[self.spv]
        derate=np.clip((s.cutoff_C-self.temperature)/(s.cutoff_C-s.derate_C),0.,1.)
        out=motor*derate
        demand=float(self._electrical(out,w)[0].sum());self.max_bus_request=max(self.max_bus_request,demand)
        if demand>s.bus_W:
            self.bus_limited_ticks+=1
            # Monotone positive scale, preserves torque directions.
            lo,hi=0.,1.
            for _ in range(14):
                mid=(lo+hi)/2
                if self._electrical(out*mid,w)[0].sum()<=s.bus_W:lo=mid
                else:hi=mid
            out*=lo
        self.max_bus_command=max(self.max_bus_command,float(self._electrical(out,w)[0].sum()))
        return out
    def step(self,*args,**kwargs):
        if not self.transport_active:return super().step(*args,**kwargs)
        d=self.data;p=self.profile;requested=d.ctrl[self.command_ids].copy();self.command_fifo.append(requested)
        delayed=self.command_fifo[0]
        self.reaction_mode_fifo.append(self.reaction_mode_requested)
        self.reaction_mode_delayed=self.reaction_mode_fifo[0]
        raw=(delayed[:4]-self.carriage_filtered)*(1.-np.exp(-self.dt/(p.command_tau_ms*.001)))
        limit=self.carriage_speed*self.dt
        self.carriage_slew_samples+=int(np.count_nonzero(np.abs(raw)>limit))
        self.carriage_filtered+=np.clip(raw,-limit,limit)
        d.ctrl[self.pa]=self.carriage_filtered;d.ctrl[self.proxy]=delayed[4:]
        velocity=d.qvel[self.pv];ratio=np.abs(velocity)/self.carriage_speed
        self.max_carriage_speed_ratio=max(self.max_carriage_speed_ratio,float(np.max(ratio)))
        available=np.clip(1.-ratio,0.,1.);ranges=self.carriage_base.copy()
        ranges[:,1]*=np.where(velocity>0,available,1.);ranges[:,0]*=np.where(velocity<0,available,1.)
        self.model.actuator_forcerange[self.pa]=ranges
        events=super().step(*args,**kwargs)
        draw,current,copper=self._electrical(d.actuator_force[self.motors],d.qvel[self.spv])
        watts=float(draw.sum());self.max_bus_measured_est=max(self.max_bus_measured_est,watts)
        self.total_electrical_J+=watts*self.dt;self.max_phase_current=max(self.max_phase_current,float(current.max()))
        s=self.supply;self.temperature+=(copper-(self.temperature-s.ambient_C)/s.thermal_resistance_C_W)*self.dt/s.thermal_capacity_J_C
        self.max_temp=max(self.max_temp,float(self.temperature.max()));self.sensor_fifo.append(self._snapshot())
        d.ctrl[self.command_ids]=requested
        return events
    def drive_report(self):
        result=super().drive_report();result['realism']=dict(profile=asdict(self.profile),supply=asdict(self.supply),local_drive_encoder_feedback=self.local_feedback,
             bus_requested_peak_W=self.max_bus_request,bus_command_peak_W=self.max_bus_command,bus_estimated_actual_peak_W=self.max_bus_measured_est,
             bus_limited_ticks=self.bus_limited_ticks,electrical_estimated_energy_J=self.total_electrical_J,max_estimated_phase_current_A=self.max_phase_current,
             max_estimated_motor_temperature_C=self.max_temp,max_carriage_speed_ratio=self.max_carriage_speed_ratio,carriage_slew_samples=self.carriage_slew_samples,ik_projection_count=self.ik_projection_count,ik_projection_max_mm=self.ik_projection_max_mm,
             limitations=['hypothetical parameters','fixed wrist routing moment arms','estimated DC equivalent power/temperature, not calibrated motor or electrical model',
                          'bus model covers the new spool motors, not axial roll/carriage', 'trajectory planner still has nominal geometry and physical safety evaluation privileged state'])
        return result
