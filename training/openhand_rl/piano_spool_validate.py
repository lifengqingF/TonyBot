"""R1 validation: isolated real cable axes and weighted-key contact."""
from __future__ import annotations
import argparse
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from . import piano_scale_bridge as b
from .piano_spool_tendon import SpoolTendonPiano,SpoolParams
from .piano import PianoKeyParams
from .piano_acceptance import CONTACT_CAP_N
from .common import json_write,provenance,sha256

def report_ok(report):
    return bool(report['max_proxy_force']<1e-9 and report['tendon_torque_max_error_Nm']<1e-7 and report['min_tension_N']>=0 and
                report['max_tension_N']<=report['params']['max_tension_N']+1e-7 and report['spool_limit_samples']==0 and
                report['max_motor_torque_Nm']<=report['params']['motor_stall_Nm']+1e-7)

def axis_case(plant,axis):
    p=plant;p.start_realism();q0=p.data.qpos[p.fq[1]].copy();goal=q0.copy()
    goal[axis]+=([.08,.30,.27,.22][axis])
    p.set_digit(1,goal)
    inter=wrong=other=0;settle=None;maxerr=0.
    for i in range(500):
        p.step();w,npad,c,_=p.contacts({});wrong+=w+npad;inter+=c
        err=np.abs(p.data.qpos[p.fq[1]]-goal);maxerr=max(maxerr,float(np.max(np.delete(err,axis))))
        if settle is None and err[axis]<.02:settle=(i+1)*p.dt
    end=p.data.qpos[p.fq[1]].copy();err=np.abs(end-goal)
    p.set_digit(1,q0)
    for _ in range(500):
        p.step();w,npad,c,_=p.contacts({});wrong+=w+npad;inter+=c
    returned=p.data.qpos[p.fq[1]].copy();report=p.drive_report()
    ok=bool(max(err)<.03 and np.max(abs(returned-q0))<.03 and not(wrong or inter) and report_ok(report))
    return dict(success=ok,axis=axis,goal=goal.tolist(),end=end.tolist(),returned=returned.tolist(),start=q0.tolist(),max_other_axis_error=maxerr,first_within_20mrad_s=settle,wrong=wrong,inter=inter,drive=report,trace=p.tendon_rows)

def key_case(params,spool,yaw,seed,count,lead_on,lead_off,depth_margin,whole=False,digit=1,midi=62,single=False,short_reach=False):
    p1,short,thumb,roll=b.NETS
    factory=lambda pp,rr:SpoolTendonPiano(pp,roll_net=rr,spool=spool,driven=(0,1,2,3,4) if whole else (1,),depth_margin_mm=depth_margin,pitch=whole)
    r=b.Bridge(p1,short,thumb,roll,params,seed,initial_yaw=yaw,plant_factory=factory,initial_assign={digit:midi} if single else None,initial_reaches=(.045,.042,.038,.050,.052) if short_reach else None);p=r.p
    r.assign={digit:midi};r.pos={digit:r.pos[digit]}
    failed=None
    try:
        for i in range(count):r.press(digit,midi,.6+i*.65,lead_on=lead_on,lead_off=lead_off)
    except ValueError as e:failed=str(e)
    events=p.events;expected=['key_on','key_off']*count;report=p.drive_report()
    errors=[1000*(e['time_s']-(.6+(i//2)*.65+(.16 if i%2 else 0.))) for i,e in enumerate(events)]
    rearmed=all(not p._pressed[n] and p.depth_m(n)<.001 for n in p.notes)
    ok=bool(failed is None and [e['type'] for e in events]==expected and all(e['midi']==midi for e in events)
        and len(errors)==2*count and max(map(abs,errors),default=1000)<=35 and np.percentile(np.abs(errors),95)<=20
        and not(r.wrong or r.nonpad or r.inter or r.breach) and rearmed and report_ok(report))
    return dict(success=ok,failure=failed,events=events,errors_ms=errors,max_event_ms=max(map(abs,errors),default=None),
        wrong=r.wrong,nonpad=r.nonpad,inter=r.inter,breach=r.breach,peak_N=r.peak,rearmed=bool(rearmed),
        drive=report,trace=p.tendon_rows,collisions=r.collisions,hand_trace=r.trace,whole=whole,digit=digit,midi=midi,actual_pitch_rad=float(p.data.qpos[p.pitch_q]) if whole else None)

def pitch_case(params,spool,seed,combined=False):
    rng=np.random.default_rng(seed);p=SpoolTendonPiano(params,roll_net=b.NETS[3],spool=spool,driven=(1,) if combined else (),pitch=True)
    p.start_realism();start=p.palm_pose().copy();z0=float(p.data.site_xpos[p.tip[1],2]);q0=p.data.qpos[p.fq[1]].copy()
    samples=[];wrong=inter=0;roll_peak=0.
    for target,offset in [(float(rng.uniform(.20,.23) if combined else rng.uniform(.15,.23)),.06 if combined else .10),(float(rng.uniform(-.23,-.14)),.20),(0.,0.)]:
        q=q0.copy();q[1]+=offset if combined else 0.
        p.set_pitch(target)
        if combined:p.set_digit(1,q)
        # Dwell defined ahead of evaluation, independent of the result.
        for _ in range(1000):
            p.step();w,n,c,_=p.contacts({});wrong+=w+n;inter+=c
            roll_peak=max(roll_peak,abs(float(p.data.qpos[p.roll_q])))
        actual=float(p.data.qpos[p.pitch_q]);z=float(p.data.site_xpos[p.tip[1],2])
        samples.append(dict(target=target,actual=actual,error_deg=abs(actual-target)*180/np.pi,tip_delta_mm=1000*(z-z0),
            palm_xyz_delta_mm=float(1000*np.linalg.norm(p.palm_pose()[:3]-start[:3])),
            finger_error_rad=float(np.max(abs(p.data.qpos[p.fq[1]]-q))) if combined else 0.))
    rep=p.drive_report();ok=bool(all(x['error_deg']<=.03*180/np.pi and x['finger_error_rad']<.03 for x in samples) and not(wrong or inter)
        and roll_peak<.105 and report_ok(rep) and samples[0]['tip_delta_mm']>5 and samples[1]['tip_delta_mm']<0)
    return dict(success=ok,combined=combined,samples=samples,wrong=wrong,inter=inter,roll_peak_deg=roll_peak*180/np.pi,drive=rep,trace=p.tendon_rows)

def whole_case(params,spool,seed):
    rng=np.random.default_rng(seed);p=SpoolTendonPiano(params,roll_net=b.NETS[3],spool=spool,driven=(0,1,2,3,4),pitch=True)
    p.start_realism();q0={d:p.data.qpos[p.fq[d]].copy() for d in range(5)}
    results=[];wrong=inter=0;roll_peak=0.
    for target,flex in [(float(rng.uniform(.17,.23)),.07),(float(rng.uniform(-.21,-.15)),.11),(0.,0.)]:
        q={d:q0[d].copy() for d in range(5)}
        for d in range(5):
            q[d][1]+=flex
            if d==1:q[d][0]+=.018 if flex else 0.
            if d==4:q[d][0]-=.018 if flex else 0.
            p.set_digit(d,q[d])
        p.set_pitch(target)
        for _ in range(1000):
            p.step();w,n,c,_=p.contacts({});wrong+=w+n;inter+=c
            roll_peak=max(roll_peak,abs(float(p.data.qpos[p.roll_q])))
        actual=float(p.data.qpos[p.pitch_q]);errors={str(d):float(np.max(np.abs(p.data.qpos[p.fq[d]]-q[d]))) for d in range(5)}
        results.append(dict(target=target,actual=actual,error_deg=abs(actual-target)*180/np.pi,finger_errors_rad=errors))
    rep=p.drive_report();ok=bool(all(x['error_deg']<=.03*180/np.pi and max(x['finger_errors_rad'].values())<.03 for x in results) and not(wrong or inter)
        and roll_peak<.105 and report_ok(rep) and rep['physical_spools']==44)
    return dict(success=ok,samples=results,wrong=wrong,inter=inter,roll_peak_deg=roll_peak*180/np.pi,drive=rep,trace=p.tendon_rows)

def worker(args):
    i,seed,params,spool,yaw,mode,repeat,lead_on,lead_off,depth_margin,short_reach,thumb_lead=args
    if mode=='axis':
        r=axis_case(SpoolTendonPiano(params,roll_net=b.NETS[3],spool=spool,driven=(1,)),i%4)
    elif mode in ('pitch','combined'):r=pitch_case(params,spool,seed,combined=mode=='combined')
    elif mode=='whole':r=whole_case(params,spool,seed)
    elif mode=='scale_singles':
        digit,midi=((0,60),(1,62),(2,64),(0,65),(1,67),(2,69),(3,71),(4,72))[i%8]
        try:r=key_case(params,spool,yaw,seed,repeat,thumb_lead if digit==0 and thumb_lead is not None else lead_on,lead_off,depth_margin,whole=True,digit=digit,midi=midi,single=True,short_reach=short_reach)
        except ValueError as e:r=dict(success=False,failure=str(e),digit=digit,midi=midi,events=[],errors_ms=[],wrong=0,inter=0,drive=None)
    else:r=key_case(params,spool,yaw,seed,repeat,lead_on,lead_off,depth_margin,whole=mode=="wholekey")
    if i:r.pop('trace',None);r.pop('hand_trace',None)
    return r

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','wrist','out'):a.add_argument('--'+n,type=Path,required=True)
    a.add_argument('--seed',type=int,required=True);a.add_argument('--count',type=int,default=4);a.add_argument('--workers',type=int,default=4)
    a.add_argument('--mode',choices=['axis','key','pitch','combined','whole','wholekey','scale_singles'],default='axis');a.add_argument('--repeat',type=int,default=1);a.add_argument('--randomize',action='store_true');a.add_argument('--joint-kp',type=float);a.add_argument('--joint-kd',type=float);a.add_argument('--spool-kp',type=float);a.add_argument('--spool-kd',type=float);a.add_argument('--lead-on',type=float,default=.105);a.add_argument('--lead-off',type=float,default=.055);a.add_argument('--depth-margin',type=float,default=0.);a.add_argument('--short-reach',action='store_true');a.add_argument('--thumb-lead',type=float)
    cfg=a.parse_args();rng=np.random.default_rng(cfg.seed);jobs=[];rows=[]
    for i in range(cfg.count):
        params=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)))
        spool=SpoolParams.sample(rng) if cfg.randomize else SpoolParams()
        spool=replace(spool,**{k:v for k,v in [('joint_kp_scale',cfg.joint_kp),('joint_kd_scale',cfg.joint_kd),('spool_kp',cfg.spool_kp),('spool_kd',cfg.spool_kd)] if v is not None})
        jobs.append((i,cfg.seed+i,params,spool,float(rng.uniform(.16,.21)),cfg.mode,cfg.repeat,cfg.lead_on,cfg.lead_off,cfg.depth_margin,cfg.short_reach,cfg.thumb_lead))
    paths=(cfg.p1,cfg.short,cfg.thumb,cfg.wrist)
    with ProcessPoolExecutor(max_workers=cfg.workers,initializer=b.init_worker,initargs=paths) as pool:
        for i,r in enumerate(pool.map(worker,jobs)):
            rows.append(r)
            print(i,r['success'],r.get('failure'),r.get('axis'),r.get('errors_ms'),r.get('max_other_axis_error'),r['wrong'],r['inter'],(r.get('drive') or {}).get('max_proxy_force'),(r.get('drive') or {}).get('max_tension_N'),flush=True)
    json_write(cfg.out,dict(source=provenance(),seed=cfg.seed,mode=cfg.mode,count=cfg.count,repeat=cfg.repeat,lead_on=cfg.lead_on,lead_off=cfg.lead_off,depth_margin_mm=cfg.depth_margin,short_reach=cfg.short_reach,thumb_lead=cfg.thumb_lead,randomize=cfg.randomize,rows=rows,passed=sum(r['success'] for r in rows),policy_sha256=[sha256(p) for p in paths]))
if __name__=='__main__':main()
