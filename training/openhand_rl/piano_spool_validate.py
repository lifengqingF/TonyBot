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

def key_case(params,spool,yaw,seed,count,lead_on,lead_off,depth_margin):
    p1,short,thumb,roll=b.NETS
    factory=lambda pp,rr:SpoolTendonPiano(pp,roll_net=rr,spool=spool,driven=(1,),depth_margin_mm=depth_margin)
    r=b.Bridge(p1,short,thumb,roll,params,seed,initial_yaw=yaw,plant_factory=factory);p=r.p
    r.assign={1:62};r.pos={1:r.pos[1]}
    failed=None
    try:
        for i in range(count):r.press(1,62,.6+i*.65,lead_on=lead_on,lead_off=lead_off)
    except ValueError as e:failed=str(e)
    events=p.events;expected=['key_on','key_off']*count;report=p.drive_report()
    errors=[1000*(e['time_s']-(.6+(i//2)*.65+(.16 if i%2 else 0.))) for i,e in enumerate(events)]
    rearmed=all(not p._pressed[n] and p.depth_m(n)<.001 for n in p.notes)
    ok=bool(failed is None and [e['type'] for e in events]==expected and all(e['midi']==62 for e in events)
        and len(errors)==2*count and max(map(abs,errors),default=1000)<=35 and np.percentile(np.abs(errors),95)<=20
        and not(r.wrong or r.nonpad or r.inter or r.breach) and rearmed and report_ok(report))
    return dict(success=ok,failure=failed,events=events,errors_ms=errors,max_event_ms=max(map(abs,errors),default=None),
        wrong=r.wrong,nonpad=r.nonpad,inter=r.inter,breach=r.breach,peak_N=r.peak,rearmed=bool(rearmed),
        drive=report,trace=p.tendon_rows,collisions=r.collisions,hand_trace=r.trace)

def worker(args):
    i,seed,params,spool,yaw,mode,repeat,lead_on,lead_off,depth_margin=args
    if mode=='axis':
        r=axis_case(SpoolTendonPiano(params,roll_net=b.NETS[3],spool=spool,driven=(1,)),i%4)
    else:r=key_case(params,spool,yaw,seed,repeat,lead_on,lead_off,depth_margin)
    if i:r.pop('trace');r.pop('hand_trace',None)
    return r

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','wrist','out'):a.add_argument('--'+n,type=Path,required=True)
    a.add_argument('--seed',type=int,required=True);a.add_argument('--count',type=int,default=4);a.add_argument('--workers',type=int,default=4)
    a.add_argument('--mode',choices=['axis','key'],default='axis');a.add_argument('--repeat',type=int,default=1);a.add_argument('--randomize',action='store_true');a.add_argument('--joint-kp',type=float);a.add_argument('--joint-kd',type=float);a.add_argument('--spool-kp',type=float);a.add_argument('--spool-kd',type=float);a.add_argument('--lead-on',type=float,default=.105);a.add_argument('--lead-off',type=float,default=.055);a.add_argument('--depth-margin',type=float,default=0.)
    cfg=a.parse_args();rng=np.random.default_rng(cfg.seed);jobs=[];rows=[]
    for i in range(cfg.count):
        params=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)))
        spool=SpoolParams.sample(rng) if cfg.randomize else SpoolParams()
        spool=replace(spool,**{k:v for k,v in [('joint_kp_scale',cfg.joint_kp),('joint_kd_scale',cfg.joint_kd),('spool_kp',cfg.spool_kp),('spool_kd',cfg.spool_kd)] if v is not None})
        jobs.append((i,cfg.seed+i,params,spool,float(rng.uniform(.16,.21)),cfg.mode,cfg.repeat,cfg.lead_on,cfg.lead_off,cfg.depth_margin))
    paths=(cfg.p1,cfg.short,cfg.thumb,cfg.wrist)
    with ProcessPoolExecutor(max_workers=cfg.workers,initializer=b.init_worker,initargs=paths) as pool:
        for i,r in enumerate(pool.map(worker,jobs)):
            rows.append(r)
            print(i,r['success'],r.get('failure'),r.get('axis'),r.get('errors_ms'),r.get('max_other_axis_error'),r['wrong'],r['inter'],r['drive']['max_proxy_force'],r['drive']['max_tension_N'],flush=True)
    json_write(cfg.out,dict(source=provenance(),seed=cfg.seed,mode=cfg.mode,count=cfg.count,repeat=cfg.repeat,lead_on=cfg.lead_on,lead_off=cfg.lead_off,depth_margin_mm=cfg.depth_margin,randomize=cfg.randomize,rows=rows,passed=sum(r['success'] for r in rows),policy_sha256=[sha256(p) for p in paths]))
if __name__=='__main__':main()
