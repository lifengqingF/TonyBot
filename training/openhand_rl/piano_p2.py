"""P2: shared fixed palm, independent articulated fingers and contact telemetry.

The P1 neural depth policy is reused per finger with a goal scheduler. This
is transfer of the trained policy, not a newly learned coordination policy.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import mujoco
import torch
from .piano import Piano,PianoKeyParams
from .piano_p1 import (FINGER_LENGTHS,BASE_Y,BASE_Z,PAD_RADIUS,TARGET_Y,CONTROL_DT,
    PHYSICS_DT,JOINTS,LIMITS,TORQUES,KP,KV,ik)
from .piano_p1_train import model
from .piano_acceptance import Cue,match_events,CONTACT_CAP_N
from .common import json_write,sha256,provenance

FINGER_NOTES=(62,64)
MODES=("alternate","repeat_left","repeat_right","simultaneous")
DEV_SEED=20270111
TEST_SEED=20270112
PERIOD=.25
HOLD=.16
MAX_INTERVAL_ERROR_MS=25.
MAX_SYNC_MS=20.

def augment_multi(xml,keys,notes,base_y,base_z):
    root=ET.fromstring(xml);world=root.find("worldbody")
    x={k.midi:k.x_m for k in keys};mid=np.mean([x[n] for n in notes])
    palm=ET.SubElement(world,"body",name="shared_palm",pos=f"{mid:.10g} {base_y-.018} {base_z}")
    width=(max(x[n] for n in notes)-min(x[n] for n in notes))/2+.012
    ET.SubElement(palm,"geom",name="palm_shell",type="box",size=f"{width:.10g} .018 .008",
        rgba=".55 .63 .74 1",contype="2",conaffinity="1")
    act=ET.SubElement(root,"actuator")
    bits=[4<<i for i in range(len(notes))]
    for n,bit in zip(notes,bits):
        prefix=f"finger_{n}";parent=palm
        # Each finger collides with piano and other fingers, never its own links.
        typ=2|bit;aff=1|sum(b for b in bits if b!=bit)
        for i,(j,length,limits) in enumerate(zip(JOINTS,FINGER_LENGTHS,LIMITS)):
            pos=f"{x[n]-mid:.10g} .018 0" if i==0 else f"0 {FINGER_LENGTHS[i-1]} 0"
            b=ET.SubElement(parent,"body",name=f"{prefix}_{j}",pos=pos,gravcomp="1")
            ET.SubElement(b,"joint",name=f"{prefix}_{j}_hinge",type="hinge",axis="-1 0 0",
                range=" ".join(map(str,limits)),damping=".0008",armature=".000025")
            start=.004 if i==0 else .002;end=length-(.006 if i==2 else .003)
            ET.SubElement(b,"geom",name=f"{prefix}_{j}_link",type="capsule",
                fromto=f"0 {start} 0 0 {end} 0",size=str([.006,.005,.0035][i]),
                mass=str([.012,.008,.005][i]),rgba=".66 .71 .78 1",
                contype=str(typ),conaffinity=str(aff),solref=".004 1",friction=".65 .01 .001")
            parent=b
        ET.SubElement(parent,"geom",name=f"{prefix}_pad",type="sphere",
            pos=f"0 {FINGER_LENGTHS[-1]} 0",size=str(PAD_RADIUS),mass=".003",
            rgba=".75 .62 .43 1",contype=str(typ),conaffinity=str(aff),
            solref=".004 1",friction=".65 .01 .001")
        ET.SubElement(parent,"site",name=f"{prefix}_tip",pos=f"0 {FINGER_LENGTHS[-1]} 0",size=".001")
        for j,g,v,t,l in zip(JOINTS,KP,KV,TORQUES,LIMITS):
            ET.SubElement(act,"position",name=f"{prefix}_{j}_servo",joint=f"{prefix}_{j}_hinge",
                kp=str(g),kv=str(v),ctrlrange=" ".join(map(str,l)),forcerange=f"{-t} {t}")
    return ET.tostring(root,encoding="unicode")

class MultiFingerPiano(Piano):
    def __init__(self,params=PianoKeyParams(),notes=FINGER_NOTES,base_y=BASE_Y,base_z=BASE_Z):
        self.fingers=tuple(notes);self.base_y=base_y;self.base_z=base_z
        super().__init__(first=min(notes)-2,last=max(notes)+2,params=params,dt=PHYSICS_DT,
            augment_xml=lambda xml,keys:augment_multi(xml,keys,notes,base_y,base_z))
        self.fq={};self.fv={};self.act={};self.tip={};self.owner={};self.pad={};self.rest_z={};self.target_z={};self.rest={}
        for n in self.fingers:
            prefix=f"finger_{n}"
            joints=[int(self.model.joint(f"{prefix}_{j}_hinge").id) for j in JOINTS]
            self.fq[n]=self.model.jnt_qposadr[joints];self.fv[n]=self.model.jnt_dofadr[joints]
            self.act[n]=[int(self.model.actuator(f"{prefix}_{j}_servo").id) for j in JOINTS]
            self.tip[n]=int(self.model.site(f"{prefix}_tip").id)
            self.pad[n]=int(self.model.geom(f"{prefix}_pad").id)
            for name in [f"{prefix}_{j}_link" for j in JOINTS]+[f"{prefix}_pad"]:
                self.owner[int(self.model.geom(name).id)]=n
            self.rest_z[n]=self.geometry[n].top_z_m+PAD_RADIUS+.004
            self.target_z[n]=self.geometry[n].top_z_m+PAD_RADIUS-.0092
            self.rest[n]=ik(TARGET_Y,self.rest_z[n],base_y,base_z)
        self.reset_fingers()
    def reset_fingers(self):
        self.reset(settle_s=0.)
        for n in self.fingers:
            self.data.qpos[self.fq[n]]=self.rest[n];self.data.ctrl[self.act[n]]=self.rest[n]
        mujoco.mj_forward(self.model,self.data)
        for _ in range(120):self.step()
        self.data.time=0.;self.events.clear()
    def set_pose(self,n,z):
        self.data.ctrl[self.act[n]]=ik(TARGET_Y,z,self.base_y,self.base_z)
    def obs(self,n,active,speed,pos):
        return np.array([float(active),speed/.2,(pos-self.target_z[n])/.014,(self.rest_z[n]-pos)/.014,
            (self.data.site_xpos[self.tip[n]][2]-self.rest_z[n])/.014,
            *self.data.qpos[self.fq[n]],*(self.data.qvel[self.fv[n]]/10),
            self.depth_m(n)/.01,self.velocity_m_s(n)/.25,self._contact[n]/4],dtype=np.float32)
    def contact_summary(self):
        wrong=nonpad=inter=0;f=np.zeros(6);inter_peak=0.
        for i,c in enumerate(self.data.contact):
            a,b=int(c.geom1),int(c.geom2)
            p,q=self.owner.get(a),self.owner.get(b)
            k=self.key_geoms.get(a,self.key_geoms.get(b))
            mujoco.mj_contactForce(self.model,self.data,i,f)
            if f[0]<=1e-5:continue
            if p is not None and q is not None and p!=q:
                inter+=1;inter_peak=max(inter_peak,float(f[0]))
            if k is not None:
                finger=p if p is not None else q
                if finger!=k:wrong+=1
                if finger is None or self.pad[finger] not in (a,b):nonpad+=1
        return wrong,nonpad,inter,inter_peak

def sequences(mode,start=.18,hold=HOLD,reverse=False):
    left,right=FINGER_NOTES if not reverse else FINGER_NOTES[::-1]
    if mode=="simultaneous":
        return [Cue(n,start+i*.5,start+i*.5+hold) for i in range(4) for n in (left,right)]
    if mode=="alternate":order=[left,right]*4
    elif mode=="repeat_left":order=[left]*8
    elif mode=="repeat_right":order=[right]*8
    else:raise ValueError(mode)
    return [Cue(n,start+i*PERIOD,start+i*PERIOD+hold) for i,n in enumerate(order)]

def cadence(score):
    groups={}
    for e in score["matches"]:
        if e["type"]=="key_on":groups.setdefault(round(e["cue_s"],7),[]).append(e["actual_s"])
    ordered=sorted(groups.items());inter=[]
    for (a,x),(b,y) in zip(ordered,ordered[1:]):
        inter.append(1000*(np.mean(y)-np.mean(x)-(b-a)))
    skew=[1000*(max(x)-min(x)) for _,x in ordered if len(x)>1]
    return float(max(map(abs,inter),default=0.)),float(max(skew,default=0.))

def trial(cues,net,params=PianoKeyParams(),speed=.16,base_y=BASE_Y,base_z=BASE_Z,
          notes=FINGER_NOTES,trace=False):
    p=MultiFingerPiano(params,notes,base_y,base_z)
    pos=p.rest_z.copy();peak=0.;peak_total=0.;wrong=nonpad=inter=breach=0;inter_peak=0.;rows=[]
    end=max(c.off for c in cues)+.45
    for i in range(round(end/p.dt)):
        t=i*p.dt
        if i%round(CONTROL_DT/p.dt)==0:
            active={n:any(c.midi==n and c.on<=t<c.off for c in cues) for n in notes}
            obs=np.stack([p.obs(n,active[n],speed,pos[n]) for n in notes])
            with torch.no_grad(): actions=net(torch.from_numpy(obs)).flatten().numpy()
            for n,action in zip(notes,actions):
                lim=speed*CONTROL_DT*1000 if active[n] else .8
                delta=float(np.clip(action,-lim,.8))*.001
                if not np.isfinite(delta):raise ValueError("non-finite policy")
                if active[n] and p._contact[n]>3.:delta=max(delta,.0003)
                pos[n]=float(np.clip(pos[n]+delta,p.target_z[n],p.rest_z[n]))
                p.set_pose(n,pos[n])
        new=p.step()
        cur=max(p._contact.values());peak=max(peak,cur);peak_total=max(peak_total,sum(p._contact.values()));breach+=int(cur>CONTACT_CAP_N)
        w,b,c,f=p.contact_summary();wrong+=w;nonpad+=b;inter+=c;inter_peak=max(inter_peak,f)
        if trace and (i%5==0 or new):
            rows.append({"t":p.data.time,"fingers":[{"key":n,
                "links":[p.data.xpos[int(p.model.body(f"finger_{n}_{j}").id)].tolist() for j in JOINTS]+
                    [p.data.site_xpos[p.tip[n]].tolist()],
                "q":p.data.qpos[p.fq[n]].tolist(),"ctrl":p.data.ctrl[p.act[n]].tolist(),
                "force_N":p._contact[n],"depth_mm":1000*p.depth_m(n),
                "key_velocity_mm_s":1000*p.velocity_m_s(n)} for n in notes],"events":new})
    score=match_events(cues,p.events)
    rearmed=all(p.depth_m(n)<.001 and not p._pressed[n] for n in p.notes)
    interval_error,skew=cadence(score)
    correct=not(score["missing"] or score["extras"] or breach or wrong or nonpad or inter) and rearmed
    success=correct and interval_error<=MAX_INTERVAL_ERROR_MS and skew<=MAX_SYNC_MS
    return dict(success=bool(success),physical_success=bool(correct),score=score,events=p.events,peak_N=peak,peak_total_N=peak_total,
        force_breach_samples=breach,wrong_samples=wrong,nonpad_samples=nonpad,
        finger_collision_samples=inter,finger_collision_peak_N=inter_peak,rearmed=rearmed,
        max_interval_error_ms=interval_error,max_sync_skew_ms=skew,trace=rows)

def jobs(seed,per_mode):
    rng=np.random.default_rng(seed)
    result=[]
    for mode in MODES:
        for j in range(per_mode):
            kw=dict(params=PianoKeyParams(downweight_g=float(rng.uniform(47.5,52.5)),
                upweight_g=float(rng.uniform(23.75,26.25))),
                speed=float(.16*rng.uniform(.96,1.04)),
                base_y=BASE_Y+float(rng.uniform(-.0007,.0007)),
                base_z=BASE_Z+float(rng.uniform(-.0007,.0007)))
            cues=sequences(mode,float(rng.uniform(.13,.23)),hold=float(rng.uniform(.152,.168)),
                          reverse=bool(rng.integers(0,2)) if mode in ("alternate","simultaneous") else False)
            result.append((mode,j,cues,kw))
    return result

NET=None
def init_worker(path):
    global NET
    torch.set_num_threads(1);NET=model()
    NET.load_state_dict(torch.load(path,map_location="cpu",weights_only=True));NET.eval()
def work(job):
    mode,j,cues,kw=job
    r=trial(cues,NET,**kw)
    return {"mode":mode,"index":j,"cues":[asdict(c) for c in cues],
        "settings":{**kw,"params":asdict(kw["params"])},**{k:v for k,v in r.items() if k!="trace"}}

def summarize(rows):
    ons=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_on"]
    offs=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_off"]
    return {"trials":len(rows),"full_success":sum(r["success"] for r in rows),
       "physical_success":sum(r["physical_success"] for r in rows),"commanded_presses":sum(len(r["cues"]) for r in rows),
       "expected_events":sum(r["score"]["expected"] for r in rows),
       "matched_events":sum(len(r["score"]["matches"]) for r in rows),
       "missing_events":sum(len(r["score"]["missing"]) for r in rows),"extra_events":sum(len(r["score"]["extras"]) for r in rows),
       "peak_N":max(r["peak_N"] for r in rows),"force_breach_samples":sum(r["force_breach_samples"] for r in rows),
       "wrong_samples":sum(r["wrong_samples"] for r in rows),"nonpad_samples":sum(r["nonpad_samples"] for r in rows),
       "finger_collision_samples":sum(r["finger_collision_samples"] for r in rows),
       "all_rearmed":all(r["rearmed"] for r in rows),
       "max_interval_error_ms":max(r["max_interval_error_ms"] for r in rows),"max_sync_skew_ms":max(r["max_sync_skew_ms"] for r in rows),
       "on_median_ms":float(np.median(ons)) if ons else None,"on_p95_ms":float(np.percentile(ons,95)) if ons else None,
       "off_median_ms":float(np.median(offs)) if offs else None,"off_p95_ms":float(np.percentile(offs,95)) if offs else None}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--policy",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);ap.add_argument("--suite",choices=["dev","test"],required=True)
    ap.add_argument("--workers",type=int,default=5);a=ap.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    seed,number=(DEV_SEED,8) if a.suite=="dev" else (TEST_SEED,25)
    cases=jobs(seed,number);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.policy,)) as pool:
        for r in pool.map(work,cases,chunksize=2):
            rows.append(r)
            if len(rows)%20==0:print(len(rows),"/",len(cases),flush=True)
    summary=summarize(rows);by_mode={m:summarize([r for r in rows if r["mode"]==m]) for m in MODES}
    json_write(a.out,{"schema":"openhand.piano.p2.v1","suite":a.suite,"seed":seed,
        "policy_sha256":sha256(a.policy),"summary":summary,"by_mode":by_mode,
        "declared_cadence_Hz":4,"max_interval_error_ms":MAX_INTERVAL_ERROR_MS,
        "max_sync_ms":MAX_SYNC_MS,"provenance":provenance(),"cases":rows,
        "scope":"Shared fixed palm with two independent three-hinge fingers; P1 model transferred intact, high-level cue schedule prescribed."})
    print(summary,by_mode,flush=True)
if __name__=="__main__":main()
