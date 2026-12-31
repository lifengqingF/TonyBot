"""T3 coordination of four ordinary digits and opposed thumb on a fixed palm.

Separate learned P1 and T1 policies, real 25-axis hand, physical key events.
No audio. The high-level cue scheduler is prescribed, not a new learned
sequence planner. Initial pose is settled once before measurement.
"""
from __future__ import annotations
import argparse, math, collections
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
import numpy as np
import torch
import mujoco
from .piano_p4 import MovingPiano,FINGERS,ORIGIN,CONTROL_DT,PHYSICS_DT,lerp
from .piano import PianoKeyParams,piano_geometry
from .piano_p1_train import model,BANDS
from .piano_acceptance import Cue,match_events,CONTACT_CAP_N
from .piano_p2 import cadence
from .common import json_write,sha256,provenance

NOTES=(60,62,64,65,67)
DEV_SEED=20270133
TEST_SEED=20270134
MODES=("random_single","random_mixed","five_repeat","variable_speed","thumb_under")
SPEEDS_NORMAL=(.065,.11,.16)
SPEEDS_THUMB=(.065,.11,.15)

def init_pose(params=PianoKeyParams(),notes=NOTES,yaw=0.,reach=.045):
    p=MovingPiano(params,opposed_thumb=True)
    pose=p.plan(2,notes[2],yaw,reach=reach)
    p.reset(settle_s=0.)
    p.data.qpos[p.pq]=pose-ORIGIN;p.data.ctrl[p.pa]=pose-ORIGIN
    mujoco.mj_forward(p.model,p.data)
    assignment=dict(zip(FINGERS,notes))
    target={d:p.target(n) for d,n in assignment.items()}
    rest={d:z+np.array([0.,0.,.004]) for d,z in target.items()}
    for d in FINGERS:
        q=p.inverse(d,rest[d],pose);p.data.qpos[p.fq[d]]=q;p.data.ctrl[p.fa[d]]=q
    mujoco.mj_forward(p.model,p.data)
    for _ in range(150):p.step()
    p.data.time=0.;p.events.clear()
    return p,pose,assignment

class FixedTask:
    def __init__(self,net,thumbnet,params=PianoKeyParams(),notes=NOTES,yaw=0.,trace=False,reach=.045,record_normal=False):
        self.record_normal=record_normal;self.normal_examples=[]
        self.p,self.pose,self.assign=init_pose(params,notes,yaw,reach)
        self.net=net;self.thumbnet=thumbnet;self.trace=trace;self.rows=[];self.cues=[]
        self.peak=0.;self.peak_total=0.;self.wrong=0;self.nonpad=0;self.inter=0;self.breach=0
        self.inter_pairs=collections.Counter();self.inter_phases=collections.Counter();self.max_palm_error=0.;self.max_yaw_error=0.;self.phase="ready";self.error=None
        self.pos={d:self.p.target(n)[2]+.004 for d,n in self.assign.items()}
        self.pose_time=0.
    def step(self):
        p=self.p;ev=p.step();f=max(p._contact.values())
        self.peak=max(self.peak,f);self.peak_total=max(self.peak_total,sum(p._contact.values()));self.breach+=int(f>CONTACT_CAP_N)
        w,b,c,_=p.contacts(self.assign);self.wrong+=w;self.nonpad+=b;self.inter+=c
        if c:
            for j,ct in enumerate(p.data.contact):
                a,b=int(ct.geom1),int(ct.geom2)
                if a in p.owner and b in p.owner and p.owner[a]!=p.owner[b]:
                    f=np.zeros(6);mujoco.mj_contactForce(p.model,p.data,j,f)
                    if f[0]>1e-5:self.inter_pairs[(p.model.geom(a).name+"/"+p.model.geom(b).name)]+=1;self.inter_phases[self.phase]+=1
        e=p.palm_pose()-self.pose;self.max_palm_error=max(self.max_palm_error,float(np.linalg.norm(e[:3])*1000))
        self.max_yaw_error=max(self.max_yaw_error,float(abs(e[3])*180/math.pi))
        if self.trace and (round(p.data.time/p.dt)%10==0 or ev):
            self.rows.append({"t":p.data.time,"phase":self.phase,"palm":p.palm_pose().tolist(),
                "digits":[{"id":d,"key":self.assign.get(d),"q":p.data.qpos[p.fq[d]].tolist(),
                   "links":[p.data.xpos[j].tolist() for j in p.links[d]]+[p.data.site_xpos[p.tip[d]].tolist()]} for d in FINGERS],
                "contacts":[{"key":n,"force_N":p._contact[n],"depth_mm":p.depth_m(n)*1000} for n in p.notes if p._contact[n]>.001 or p.depth_m(n)>.001],"events":ev})
    def control(self,active,speeds):
        p=self.p
        dlist=list(self.assign)
        targets={d:p.target(self.assign[d]) for d in dlist}
        rest={d:targets[d][2]+.004 for d in dlist}
        low={d:targets[d][2]-p.contact_depth(self.assign[d],targets[d][1])*(1.065 if d!=0 else 1.) for d in dlist}
        obs=[]
        for d in dlist:
            n=self.assign[d]
            obs.append([float(active[d]),speeds[d]/.2,(self.pos[d]-low[d])/.014,(rest[d]-self.pos[d])/.014,
              (p.data.site_xpos[p.tip[d]][2]-rest[d])/.014,*p.data.qpos[p.flex_q[d]],*(p.data.qvel[p.flex_v[d]]/10),
              p.depth_m(n)/.01,p.velocity_m_s(n)/.25,p._contact[n]/4])
        with torch.no_grad():
            x=torch.tensor(obs,dtype=torch.float32);actions=self.net(x).flatten().numpy()
            for i,d in enumerate(dlist):
                if d==0:actions[i]=float(self.thumbnet(x[i]).item())
        for ai,(d,a) in enumerate(zip(dlist,actions)):
            n=self.assign[d]
            oldpos=self.pos[d]
            lim=speeds[d]*CONTROL_DT*1000 if active[d] else .8
            delta=float(np.clip(a,-lim,.8))*.001
            if active[d] and p._contact[n]>3.:delta=max(delta,.0003)
            self.pos[d]=float(np.clip(self.pos[d]+delta,low[d],rest[d]))
            if self.record_normal and d!=0:self.normal_examples.append((obs[ai],(self.pos[d]-oldpos)*1000))
            target=targets[d].copy();target[2]=self.pos[d];p.set_digit(d,p.inverse(d,target))
    def play(self,cues,speeds,preview=None):
        # Cues use absolute physics times, arbitrary phase relative to global
        # 5ms control. Palm target remains constant throughout the sequence.
        preview={} if preview is None else preview
        self.cues.extend(cues);p=self.p;end=max(c.off for c in cues)+.30;self.phase="sequence"
        while p.data.time<end-1e-8:
            t=p.data.time
            if round(t/p.dt)%round(CONTROL_DT/p.dt)==0:
                active={d:any(c.midi==n and c.on-preview.get(d,0.)<=t<c.off for c in cues) for d,n in self.assign.items()}
                self.control(active,speeds)
            self.step()
    def move_pose(self,cmd,seconds=.22):
        p=self.p;src={d:p.data.qpos[p.fq[d]].copy() for d in cmd}
        for i in range(round((seconds+.06)/p.dt)):
            if i%5==0:
                for d,q in cmd.items():p.set_digit(d,lerp(src[d],q,(i+1)*p.dt/seconds))
            self.step()
    def move_thumb_point(self,start,goal,seconds=.26):
        p=self.p
        for i in range(round((seconds+.06)/p.dt)):
            if i%5==0:p.set_digit(0,p.inverse(0,lerp(start,goal,(i+1)*p.dt/seconds)))
            self.step()
    def report(self):
        p=self.p;score=match_events(self.cues,p.events);interval,skew=cadence(score)
        rearm=all(not p._pressed[n] and p.depth_m(n)<.001 for n in p.notes)
        ok=bool(self.error is None and not(score["missing"] or score["extras"] or self.wrong or self.nonpad or self.inter or self.breach)
            and rearm and self.max_palm_error<=2.5 and skew<=20 and interval<=25)
        return {"success":ok,"failure":self.error,"cues":[asdict(c) for c in self.cues],"score":score,"events":p.events,
          "peak_N":self.peak,"peak_total_N":self.peak_total,"wrong_contacts":self.wrong,"nonpad_contacts":self.nonpad,
          "inter_finger_contacts":self.inter,"inter_pairs":dict(self.inter_pairs),"inter_phases":dict(self.inter_phases),"force_breach_samples":self.breach,"all_rearmed":bool(rearm),
          "max_palm_displacement_mm":self.max_palm_error,"max_palm_yaw_error_deg":self.max_yaw_error,
          "max_interval_error_ms":interval,"max_sync_skew_ms":skew,"duration_s":float(p.data.time),"trace":self.rows,"normal_examples":self.normal_examples}

def crossover(net,thumbnet,params=PianoKeyParams(),notes=NOTES,yaw=0.,trace=False,reach=.040,speed=.12,record_normal=False):
    """Actual fixed-palm thumb crosses under raised index to its adjacent key,
    plays that key, returns home, then normal fingers regain their targets.
    Spatial transition is analytical clearance planning, press policies learned.
    """
    task=FixedTask(net,thumbnet,params,notes,yaw,trace,reach,record_normal)
    p=task.p;original=task.assign.copy();home=notes[0];interior=notes[1]
    speeds={d:speed if d==0 else .13 for d in FINGERS}
    crossing=[];start_time=None;end_time=None
    def press(n):
        t=p.data.time+.027
        task.play([Cue(n,t,t+.34)],speeds,preview={0:.010} if n==home else {})
    def go(point,phase,seconds=.24):
        task.phase=phase;src=p.data.site_xpos[p.tip[0]].copy()
        for i in range(round((seconds+.07)/p.dt)):
            if i%5==0:p.set_digit(0,p.inverse(0,lerp(src,point,(i+1)*p.dt/seconds)))
            task.step()
            if phase=="thumb_under":
                tip=p.data.site_xpos[p.tip[0]];idx=p.data.site_xpos[p.tip[1]]
                root=p.data.xpos[p.roots[1]]
                crossing.append((float(tip[0]-root[0]),float(idx[2]-tip[2]),float(p.data.time)))
    try:
        press(home)
        task.phase="park_ordinary"
        park={d:p.park_pose(d) for d in range(1,5)}
        for q in park.values():q[0]=-.40-yaw
        task.move_pose(park,.27)
        task.assign={0:home};task.pos={0:p.target(home)[2]+.004}
        rest=p.target(home);rest[2]+=.004
        dst=p.target(interior);dst[2]+=.004
        lift_a=rest+np.array([0.,0.,.008]);lift_b=dst+np.array([0.,0.,.008])
        go(lift_a,"thumb_clear")
        start_time=p.data.time
        go(lift_b,"thumb_under",.38)
        end_time=p.data.time
        task.assign={0:interior};task.pos={0:dst[2]}
        go(dst,"thumb_align")
        press(interior)
        go(lift_b,"thumb_clear_return")
        go(lift_a,"thumb_under_return",.38)
        task.assign={0:home};task.pos={0:rest[2]}
        go(rest,"thumb_home")
        press(home)
        task.phase="restore_ordinary";task.assign=original.copy()
        rest_all={d:p.target(n)+np.array([0.,0.,.004]) for d,n in original.items()}
        task.move_pose({d:p.inverse(d,rr) for d,rr in rest_all.items() if d!=0},.30)
        task.pos={d:r[2] for d,r in rest_all.items()}
        press(notes[1])
    except ValueError as e:task.error=str(e)
    r=task.report();valid=[(x,z,t) for x,z,t in crossing if x>=-.003 and z>=.015]
    r["crossing_actual"]=bool(valid)
    r["max_signed_index_root_plane_mm"]=1000*max((x for x,z,t in crossing),default=-1.)
    r["min_vertical_separation_at_index_plane_mm"]=1000*min((z for x,z,t in crossing if x>=-.003),default=-1.)
    r["crossing_s"]=end_time-start_time if start_time is not None and end_time is not None else None
    r["fixed_palm"]=True
    r["success"]=bool(r["success"] and r["crossing_actual"] and len(task.cues)==4)
    return r

def fixtures(seed,per):
    rng=np.random.default_rng(seed);keys=[k.midi for k in piano_geometry(48,79) if k.white];groups=[tuple(keys[i:i+5]) for i in range(1,len(keys)-4)]
    rows=[]
    for mode in MODES:
        for j in range(per):
            notes=groups[int(rng.integers(len(groups)))];level=j%3 if mode=="variable_speed" else (1+j%2 if mode=="random_mixed" else 2)
            speed_factor=float(rng.uniform(.97,1.03));speeds={d:(SPEEDS_THUMB if d==0 else SPEEDS_NORMAL)[level]*speed_factor for d in FINGERS}
            t=float(rng.uniform(.131,.236));cues=[]
            counts=([] if mode=="thumb_under" else [1]*10 if mode=="random_single" else [5]*8 if mode=="five_repeat" else rng.permutation([1,2,3,4,5]*2))
            for sz in counts:
                selected=notes if mode=="five_repeat" else sorted(rng.choice(notes,sz,replace=False))
                hold=float((.32,.22,.16)[level]+rng.uniform(-.008,.008))
                interval=.25 if mode=="five_repeat" else hold+float(rng.uniform(.095,.14))
                cues.extend(Cue(int(n),t,t+hold) for n in selected);t+=interval
            params=PianoKeyParams(downweight_g=float(rng.uniform(47.5,52.5)),upweight_g=float(rng.uniform(23.75,26.25)))
            rows.append((mode,j,notes,level,speeds,cues,params,float(rng.uniform(-.04,.04))))
    return rows
NET=None;THUMB=None
def init_worker(p1,thumb):
    global NET,THUMB
    torch.set_num_threads(1);NET=model();THUMB=model()
    for n,p in [(NET,p1),(THUMB,thumb)]:n.load_state_dict(torch.load(p,weights_only=True,map_location="cpu"));n.eval()
def work(job):
    mode,j,notes,level,speeds,cues,params,yaw=job
    if mode=="thumb_under":
        r=crossover(NET,THUMB,params,notes,yaw,speed=.12*speeds[0]/.15)
    else:
        task=FixedTask(NET,THUMB,params,notes,yaw)
        try:task.play(cues,speeds)
        except ValueError as e:task.error=str(e)
        r=task.report()
    return {"mode":mode,"index":j,"notes":notes,"level":level,"yaw":yaw,"speeds":speeds,
       "params":asdict(params),**{k:v for k,v in r.items() if k not in ("trace","normal_examples")}}
def summarize(rows):
    return {"trials":len(rows),"successes":sum(r["success"] for r in rows),
       "presses":sum(len(r["cues"]) for r in rows),"expected":sum(r["score"]["expected"] for r in rows),
       "matched":sum(len(r["score"]["matches"]) for r in rows),
       "missed":sum(len(r["score"]["missing"]) for r in rows),"extra":sum(len(r["score"]["extras"]) for r in rows),
       "peak_N":max(r["peak_N"] for r in rows),"peak_total_N":max(r["peak_total_N"] for r in rows),
       "wrong_contacts":sum(r["wrong_contacts"] for r in rows),"nonpad_contacts":sum(r["nonpad_contacts"] for r in rows),
       "inter_finger_contacts":sum(r["inter_finger_contacts"] for r in rows),"force_breach_samples":sum(r["force_breach_samples"] for r in rows),
       "all_rearmed":all(r["all_rearmed"] for r in rows),"max_sync_ms":max(r["max_sync_skew_ms"] for r in rows),
       "max_interval_ms":max(r["max_interval_error_ms"] for r in rows),
       "max_palm_displacement_mm":max(r["max_palm_displacement_mm"] for r in rows),
       "actual_crossing_count":sum(bool(r.get("crossing_actual",False)) for r in rows),
       "min_index_plane_vertical_separation_mm":min((r["min_vertical_separation_at_index_plane_mm"] for r in rows if r.get("crossing_actual")),default=None)}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--p1",type=Path,required=True);a.add_argument("--thumb",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True);a.add_argument("--suite",choices=("dev","test"),required=True)
    a.add_argument("--workers",type=int,default=6);p=a.parse_args()
    if p.out.exists():raise FileExistsError(p.out)
    seed,per=(DEV_SEED,6) if p.suite=="dev" else (TEST_SEED,25)
    jobs=fixtures(seed,per);rows=[]
    with ProcessPoolExecutor(max_workers=p.workers,initializer=init_worker,initargs=(p.p1,p.thumb)) as pool:
        for r in pool.map(work,jobs,chunksize=1):
            rows.append(r)
            if len(rows)%10==0:print(len(rows),"/",len(jobs),flush=True)
    s=summarize(rows);by={m:summarize([r for r in rows if r["mode"]==m]) for m in MODES}
    json_write(p.out,{"schema":"openhand.thumb.t3.v1","suite":p.suite,"seed":seed,"summary":s,"by_mode":by,
       "normal_policy_sha256":sha256(p.p1),"thumb_policy_sha256":sha256(p.thumb),"source":provenance(),"cases":rows,
       "scope":"Fixed physical palm, new thumb and four independent normal digit policies; numeric cue scheduler."})
    print(s,by,flush=True)
if __name__=="__main__":main()
