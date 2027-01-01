"""R2 full real cable-spool hand scale, original physical note acceptance."""
from __future__ import annotations
import argparse,json
from functools import partial
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from . import piano_scale_bridge as b
from .piano_spool_tendon import SpoolTendonPiano,SpoolParams
from .piano_spool_validate import report_ok
from .piano_spool_realism import RealisticSpoolPiano,SupplyLimits
from .piano_realism import Realism
from .piano_physical_io import PhysicalPlant,strict_run
from .piano import PianoKeyParams
from .common import json_write,provenance,sha256

def direct_drive_2804(spool, supply):
    """Apply the same uncalibrated SI profile as the browser's 2804 bench."""
    path = Path(__file__).resolve().parents[2] / 'dist' / 'drive2804.json'
    motor = json.loads(path.read_text(encoding='utf8'))
    supply = replace(supply, **{k: motor[k] for k in vars(supply) if k in motor})
    spool = replace(spool, **{k: motor[k] for k in vars(spool) if k in motor},
                    motor_stall_Nm=motor['current_limit_A'] * supply.torque_constant_Nm_A,
                    motor_no_load_rads=supply.bus_V / supply.torque_constant_Nm_A)
    return spool, supply


def worker(job, motor_profile="baseline"):
    i,seed,params,spool,yaw,gap,early,cross,recover,prep,margin,quick,thumb_margin,thumb_force_ff,retreat,pitch_lift,payout,payout_gain,reaction_gain,profile,supply,lead_on,thumb_lead,lead_off,local_feedback,release_extra,index_lift,cross_arch,stage_lift,spool_vff,pre_hover,cross_hover,recovery_hover,cross_lead_extra,recovery_lead_extra,note_leads,hold_tol,strict_io,nominal_radius,thumb_tension_gain,estimate_stiffness,thumb_guard,clearance_guard,cross_search,cross_robust,approach_guard,f_release_clearance,early_start,early_duration,recovery_pitch,recovery_pinky_hover,recovery_brake,predictive_handoff,recovery_brake_horizon,recovery_brake_cap_mm,recovery_palm_brake,handoff_advance,pitch_return_fraction,recovery_finger_fraction,cross_thumb_brake,recovery_pitch_return_fraction,cross_pitch_brake,inactive_prep,cross_pitch_residual,inactive_index_prep,recovery_pitch_residual,recovery_index_fraction,trajectory_handoff,pitch_reaction_filter,reaction_cross_only=job
    nominal_spool=replace(SpoolParams(),joint_kp_scale=.12,joint_kd_scale=.18,spool_kp=.04,spool_kd=.003,pitch_kp_scale=spool.pitch_kp_scale,pitch_kd_scale=spool.pitch_kd_scale,wrist_route_radius=nominal_radius)
    if motor_profile == '2804':
        nominal_spool, _ = direct_drive_2804(nominal_spool, supply)
        spool, supply = direct_drive_2804(spool, supply)
    def factory(p,r):
        kwargs=dict(roll_net=r,spool=spool,driven=(0,1,2,3,4),pitch=True,depth_margin_mm=margin,thumb_margin_mm=thumb_margin,
                    thumb_force_ff=thumb_force_ff,payout_compensation=payout,payout_gain=payout_gain,pitch_reaction_gain=reaction_gain,pitch_reaction_filter=pitch_reaction_filter,reaction_cross_only=reaction_cross_only,spool_velocity_ff=spool_vff,thumb_tension_gain=thumb_tension_gain,estimate_stiffness=estimate_stiffness)
        if strict_io:return PhysicalPlant(p,profile=profile,supply=supply,seed=seed,local_feedback=local_feedback,controller_spool=nominal_spool,**kwargs)
        return SpoolTendonPiano(p,**kwargs) if profile is None else RealisticSpoolPiano(p,profile=profile,supply=supply,seed=seed,local_feedback=local_feedback,**kwargs)
    bridge=b.Bridge(*b.NETS,params,seed,initial_yaw=yaw,plant_factory=factory)
    p=bridge.p
    run=lambda **kw:strict_run(bridge,nominal_spool,margin,thumb_margin,thumb_guard=thumb_guard,clearance_guard=clearance_guard,approach_guard=approach_guard,f_release_clearance_mm=f_release_clearance,recovery_brake=recovery_brake,recovery_brake_horizon=recovery_brake_horizon,recovery_brake_cap_mm=recovery_brake_cap_mm,recovery_palm_brake=recovery_palm_brake,predictive_handoff=predictive_handoff,handoff_advance=handoff_advance,cross_thumb_brake=cross_thumb_brake,cross_pitch_brake=cross_pitch_brake,inactive_prep=inactive_prep,cross_pitch_residual=cross_pitch_residual,inactive_index_prep=inactive_index_prep,recovery_pitch_residual=recovery_pitch_residual,trajectory_handoff=trajectory_handoff,reaction_cross_only=reaction_cross_only,**kw) if strict_io else bridge.run(**kw)
    r=run(gap=gap,follow=gap,sequence=True,fast=True,early_mm=early,early_yaw=.045,early_start=early_start,early_duration=early_duration,
        cross_time=cross,recovery_time=recover,recovery_prep=prep,index_lift=index_lift,cross_arch=cross_arch,cross_search=cross_search,cross_robust=cross_robust,
        release_boost=0,release_extra=release_extra,park_index=True,handoff=True,quick_release=quick,
        lead_on=lead_on,thumb_lead_on=thumb_lead,lead_off=lead_off,recovery_thumb_lift_mm=retreat,transition_pitch=pitch_lift,recovery_pitch_lift=recovery_pitch,pitch_return_fraction=pitch_return_fraction,recovery_finger_fraction=recovery_finger_fraction,recovery_pitch_return_fraction=recovery_pitch_return_fraction,recovery_index_fraction=recovery_index_fraction,stage_lift_mm=stage_lift,pre_thumb_hover_mm=pre_hover,cross_thumb_hover_mm=cross_hover,recovery_hover_mm=recovery_hover,recovery_pinky_hover_mm=recovery_pinky_hover,cross_lead_extra=cross_lead_extra,recovery_lead_extra=recovery_lead_extra,note_leads=note_leads)
    ev={(e['midi'],e['type']):e['time_s'] for e in r['events']}
    holds=[1000*(ev[(n,'key_off')]-ev[(n,'key_on')]) for n in r['expected'] if (n,'key_on') in ev and (n,'key_off') in ev]
    r['holds_ms']=holds
    if hold_tol is not None:
        r['hold_gate']=len(holds)==len(r['expected']) and max(abs(h-160.) for h in holds)<=hold_tol+1e-7
        r['success']=bool(r['success'] and r['hold_gate'])
    r['drive']=p.drive_report();r['physical_pitch_rad']=float(p.data.qpos[p.pitch_q]);r['success']=bool(r['success'] and report_ok(r['drive']))
    if i:r.pop('trace')
    else:r['tendon_trace']=p.tendon_rows
    return r

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','wrist','out'):a.add_argument('--'+n,type=Path,required=True)
    a.add_argument('--seed',type=int,required=True);a.add_argument('--gap',type=float,default=.95);a.add_argument('--count',type=int,default=4)
    a.add_argument('--early',type=float,default=12);a.add_argument('--early-start',type=float,default=.025);a.add_argument('--early-duration',type=float,default=.12);a.add_argument('--cross',type=float,default=.26);a.add_argument('--recover',type=float,default=.24)
    a.add_argument('--prep',type=float,default=0.);a.add_argument('--margin',type=float,default=1.);a.add_argument('--quick',action='store_true');a.add_argument('--thumb-margin',type=float);a.add_argument('--thumb-force-ff',type=float,default=0.);a.add_argument('--retreat',type=float,default=0.);a.add_argument('--pitch-lift',type=float,default=0.);a.add_argument('--recovery-pitch',type=float);a.add_argument('--pitch-return-fraction',type=float,default=1.);a.add_argument('--recovery-finger-fraction',type=float,default=1.);a.add_argument('--recovery-pitch-return-fraction',type=float,default=1.);a.add_argument('--route-radius',type=float,default=0.);a.add_argument('--payout',action='store_true');a.add_argument('--payout-gain',type=float,default=1.);a.add_argument('--reaction-gain',type=float,default=0.);a.add_argument('--reaction-filter',type=float,default=0.);a.add_argument('--reaction-cross-only',action='store_true');a.add_argument('--stress',action='store_true');a.add_argument('--local-feedback',action='store_true');a.add_argument('--lead-on',type=float,default=.172);a.add_argument('--thumb-lead',type=float,default=.152);a.add_argument('--lead-off',type=float,default=.081);a.add_argument('--route-jitter',type=float,default=0.);a.add_argument('--pitch-kp',type=float);a.add_argument('--pitch-kd',type=float);a.add_argument('--release-extra',type=float,default=0.);a.add_argument('--index-lift',type=float,default=-.54);a.add_argument('--cross-arch',type=float,default=.018);a.add_argument('--stage-lift',type=float,default=0.);a.add_argument('--spool-vff',type=float,default=0.);a.add_argument('--pre-hover',type=float,default=0.);a.add_argument('--cross-hover',type=float,default=0.);a.add_argument('--recovery-hover',type=float,default=0.);a.add_argument('--recovery-pinky-hover',type=float,default=0.);a.add_argument('--cross-lead-extra',type=float,default=0.);a.add_argument('--recovery-lead-extra',type=float,default=0.);a.add_argument('--note-leads',type=Path);a.add_argument('--hold-tol',type=float)
    a.add_argument('--workers',type=int,default=4);a.add_argument('--strict-io',action='store_true');a.add_argument('--thumb-tension-gain',type=float,default=0.);a.add_argument('--estimate-stiffness',action='store_true');a.add_argument('--thumb-guard',action='store_true');a.add_argument('--clearance-guard',action='store_true');a.add_argument('--cross-search',type=int,default=0);a.add_argument('--cross-robust',action='store_true');a.add_argument('--approach-guard',action='store_true');a.add_argument('--f-release-clearance',type=float,default=0.);a.add_argument('--recovery-brake',type=float,default=0.);a.add_argument('--predictive-handoff',action='store_true');a.add_argument('--handoff-advance',type=float,default=0.);a.add_argument('--recovery-brake-horizon',type=float,default=.018);a.add_argument('--recovery-brake-cap-mm',type=float,default=3.);a.add_argument('--recovery-palm-brake',type=float,default=0.);a.add_argument('--cross-thumb-brake',type=float,default=0.);a.add_argument('--cross-pitch-brake',type=float,default=0.);a.add_argument('--inactive-prep',action='store_true');a.add_argument('--cross-pitch-residual',type=float,default=0.);a.add_argument('--inactive-index-prep',type=float,default=0.);a.add_argument('--recovery-pitch-residual',type=float,default=0.);a.add_argument('--recovery-index-fraction',type=float);a.add_argument('--trajectory-handoff',action='store_true')
    a.add_argument('--motor-profile', choices=['baseline','2804'], default='baseline')
    cfg=a.parse_args()
    if cfg.motor_profile == '2804' and not cfg.stress:
        a.error('2804 requires --stress for the electrical and thermal model')
    if (cfg.estimate_stiffness or cfg.thumb_guard or cfg.clearance_guard or cfg.cross_robust or cfg.approach_guard or cfg.f_release_clearance or cfg.recovery_brake or cfg.recovery_palm_brake or cfg.predictive_handoff or cfg.cross_thumb_brake or cfg.cross_pitch_brake or cfg.inactive_prep or cfg.cross_pitch_residual or cfg.recovery_pitch_residual or cfg.trajectory_handoff) and not cfg.strict_io:a.error('adaptive controls require --strict-io')
    if cfg.strict_io and not (cfg.stress and cfg.local_feedback):a.error('--strict-io requires --stress and --local-feedback')
    if not (0.<=cfg.recovery_brake<=.05 and 0.<=cfg.recovery_brake_horizon<=.05 and 0.<=cfg.recovery_brake_cap_mm<=6. and 0.<=cfg.recovery_palm_brake<=.05 and 0.<=cfg.cross_thumb_brake<=.05 and 0.<=cfg.cross_pitch_brake<=.05 and 0.<=cfg.cross_pitch_residual<=.8 and 0.<=cfg.recovery_pitch_residual<=.8):a.error('recovery braking parameters outside declared bounds')
    if not 0.<=cfg.inactive_index_prep<=.3 or (cfg.inactive_index_prep and not cfg.inactive_prep):a.error('index preparation requires screened inactive prep and fraction <=.3')
    if cfg.inactive_prep and not 0.<cfg.prep<=.4:a.error('inactive-prep fraction must be in (0,.4]')
    if not 0.<=cfg.handoff_advance<=.018 or (cfg.handoff_advance and not cfg.predictive_handoff):a.error('advanced handoff requires conservative predictive gate and <=18ms')
    if cfg.reaction_cross_only and not (cfg.strict_io and cfg.reaction_filter>0.):a.error('phase-gated compensation requires strict filtered reaction')
    if not 0.<=cfg.reaction_filter<=.05 or (cfg.reaction_filter and not cfg.strict_io):a.error('filtered reaction requires strict I/O and filter <=50ms')
    if cfg.trajectory_handoff and not cfg.predictive_handoff:a.error('trajectory handoff requires predictive handoff')
    if cfg.recovery_index_fraction is not None and not .5<=cfg.recovery_index_fraction<=1.:a.error("invalid index recovery reference fraction")
    if not (.6<=cfg.pitch_return_fraction<=1. and .75<=cfg.recovery_finger_fraction<=1. and .6<=cfg.recovery_pitch_return_fraction<=1.):a.error('invalid reference shaping fractions')
    if cfg.cross_robust and cfg.cross_search<1:a.error('--cross-robust requires positive --cross-search')
    note_leads=json.loads(cfg.note_leads.read_text())["note_leads_s"] if cfg.note_leads else None;rng=np.random.default_rng(cfg.seed);stress_rng=np.random.default_rng(cfg.seed+100000);jobs=[]
    for i in range(cfg.count):
        params=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)))
        spool=replace(SpoolParams.sample(rng),joint_kp_scale=.12,joint_kd_scale=.18,spool_kp=.04,spool_kd=.003,pitch_kp_scale=cfg.pitch_kp,pitch_kd_scale=cfg.pitch_kd,wrist_route_radius=cfg.route_radius*(1.+(stress_rng.uniform(-cfg.route_jitter,cfg.route_jitter) if cfg.route_jitter else 0.)))
        jobs.append((i,cfg.seed+i,params,spool,float(rng.uniform(.16,.21)),cfg.gap,cfg.early,cfg.cross,cfg.recover,cfg.prep,cfg.margin,cfg.quick,cfg.thumb_margin,cfg.thumb_force_ff,cfg.retreat,cfg.pitch_lift,cfg.payout,cfg.payout_gain,cfg.reaction_gain,Realism.sample(stress_rng) if cfg.stress else None,SupplyLimits.sample(stress_rng) if cfg.stress else None,cfg.lead_on,cfg.thumb_lead,cfg.lead_off,cfg.local_feedback,cfg.release_extra,cfg.index_lift,cfg.cross_arch,cfg.stage_lift,cfg.spool_vff,cfg.pre_hover,cfg.cross_hover,cfg.recovery_hover,cfg.cross_lead_extra,cfg.recovery_lead_extra,note_leads,cfg.hold_tol,cfg.strict_io,cfg.route_radius,cfg.thumb_tension_gain,cfg.estimate_stiffness,cfg.thumb_guard,cfg.clearance_guard,cfg.cross_search,cfg.cross_robust,cfg.approach_guard,cfg.f_release_clearance,cfg.early_start,cfg.early_duration,cfg.recovery_pitch,cfg.recovery_pinky_hover,cfg.recovery_brake,cfg.predictive_handoff,cfg.recovery_brake_horizon,cfg.recovery_brake_cap_mm,cfg.recovery_palm_brake,cfg.handoff_advance,cfg.pitch_return_fraction,cfg.recovery_finger_fraction,cfg.cross_thumb_brake,cfg.recovery_pitch_return_fraction,cfg.cross_pitch_brake,cfg.inactive_prep,cfg.cross_pitch_residual,cfg.inactive_index_prep,cfg.recovery_pitch_residual,cfg.recovery_index_fraction,cfg.trajectory_handoff,cfg.reaction_filter,cfg.reaction_cross_only))
    paths=(cfg.p1,cfg.short,cfg.thumb,cfg.wrist);rows=[]
    with ProcessPoolExecutor(max_workers=cfg.workers,initializer=b.init_worker,initargs=paths) as pool:
        for i,r in enumerate(pool.map(partial(worker,motor_profile=cfg.motor_profile),jobs)):
            rows.append(r);print(i,r['success'],r['failure'],r['observed'],'faults',r['wrong'],r['nonpad'],r['inter'],r['breach'],'timing',r['max_abs_ms'],flush=True)
    json_write(cfg.out,dict(source=provenance(),motor_profile=cfg.motor_profile,seed=cfg.seed,gap=cfg.gap,count=cfg.count,early=cfg.early,early_start=cfg.early_start,early_duration=cfg.early_duration,cross=cfg.cross,recover=cfg.recover,prep=cfg.prep,margin=cfg.margin,thumb_margin=cfg.thumb_margin,thumb_force_ff=cfg.thumb_force_ff,retreat=cfg.retreat,pitch_lift=cfg.pitch_lift,recovery_pitch=cfg.recovery_pitch,pitch_return_fraction=cfg.pitch_return_fraction,recovery_finger_fraction=cfg.recovery_finger_fraction,recovery_pitch_return_fraction=cfg.recovery_pitch_return_fraction,route_radius=cfg.route_radius,payout=cfg.payout,payout_gain=cfg.payout_gain,reaction_gain=cfg.reaction_gain,reaction_filter=cfg.reaction_filter,reaction_cross_only=cfg.reaction_cross_only,stress=cfg.stress,local_feedback=cfg.local_feedback,route_jitter=cfg.route_jitter,lead_on=cfg.lead_on,thumb_lead=cfg.thumb_lead,lead_off=cfg.lead_off,pitch_kp=cfg.pitch_kp,pitch_kd=cfg.pitch_kd,release_extra=cfg.release_extra,index_lift=cfg.index_lift,cross_arch=cfg.cross_arch,stage_lift=cfg.stage_lift,spool_vff=cfg.spool_vff,pre_hover=cfg.pre_hover,cross_hover=cfg.cross_hover,recovery_hover=cfg.recovery_hover,recovery_pinky_hover=cfg.recovery_pinky_hover,cross_thumb_brake=cfg.cross_thumb_brake,cross_pitch_brake=cfg.cross_pitch_brake,inactive_prep=cfg.inactive_prep,cross_pitch_residual=cfg.cross_pitch_residual,inactive_index_prep=cfg.inactive_index_prep,recovery_pitch_residual=cfg.recovery_pitch_residual,recovery_index_fraction=cfg.recovery_index_fraction,trajectory_handoff=cfg.trajectory_handoff,cross_lead_extra=cfg.cross_lead_extra,recovery_lead_extra=cfg.recovery_lead_extra,note_leads=note_leads,hold_tol_ms=cfg.hold_tol,strict_io=cfg.strict_io,thumb_tension_gain=cfg.thumb_tension_gain,estimate_stiffness=cfg.estimate_stiffness,thumb_guard=cfg.thumb_guard,clearance_guard=cfg.clearance_guard,cross_search=cfg.cross_search,cross_robust=cfg.cross_robust,approach_guard=cfg.approach_guard,f_release_clearance=cfg.f_release_clearance,recovery_brake=cfg.recovery_brake,predictive_handoff=cfg.predictive_handoff,recovery_brake_horizon=cfg.recovery_brake_horizon,recovery_brake_cap_mm=cfg.recovery_brake_cap_mm,recovery_palm_brake=cfg.recovery_palm_brake,handoff_advance=cfg.handoff_advance,quick=cfg.quick,rows=rows,passed=sum(r['success'] for r in rows),policy_sha256=[sha256(p) for p in paths]))
if __name__=='__main__':main()
