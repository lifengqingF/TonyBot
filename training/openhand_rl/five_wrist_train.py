"""Demonstration-guided V5 policy: five learned force/drive setpoints and learned wrist rate.

The analytic tendon servo is bounded, wrist target increments are learned,
and the vertical stage is still scripted. Sim-only radial five-finger proxy.
"""
from __future__ import annotations
import argparse,json,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import torch
from torch import nn
from .five_wrist_goal import FiveWristEnv,GOALS,PHASES,teacher_targets,servo,FORCE_TARGET_SCALE
from .model import Scenario,sample_scenario,MAX_DRIVE
from .env import MAX_DELTA
from .goal_hybrid import sample_easy
from .evaluate import fixture_scenarios
from .common import json_write,sha256,provenance

KEYS=("goal","phase","proprio","force_history","semantics")
TRAIN_SEED=58101
DEV_SEED=58102
NOMINAL_SEED=20270104
STRESS_SEED=20004
ANGLES=(15.,-15.,30.,-30.,60.,-60.,90.,-90.)

class FiveTargetNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.context=nn.Linear(28,10,bias=False)
        self.residual=nn.Sequential(nn.Linear(24+60+696,48),nn.LayerNorm(48),nn.ReLU(),nn.Linear(48,11),nn.Tanh())
        # Gain is fitted from teacher wrist rates rather than fixed at the teacher's gain.
        self.wrist_gain=nn.Parameter(torch.tensor(5.))
        nn.init.zeros_(self.context.weight)
        nn.init.zeros_(self.residual[-2].weight);nn.init.zeros_(self.residual[-2].bias)
    def forward(self,o):
        pair=(o["goal"].unsqueeze(2)*o["phase"].unsqueeze(1)).flatten(1)
        res=self.residual(torch.cat([o["proprio"],o["force_history"],o["semantics"]],1))
        targets=(.5+self.context(pair)+.05*res[:,:10]).clamp(0.,1.)
        rate=(self.wrist_gain*o["proprio"][:,16]+.05*res[:,10]).clamp(-1.,1.)*o["goal"][:,2]
        return torch.cat([targets,rate.unsqueeze(1)],1)
    def action(self,o):
        t=self(o);f=o["force_history"][:,-15:-10]*12.;d=o["proprio"][:,:5]*MAX_DRIVE;ph=o["phase"].argmax(1).unsqueeze(1)
        drive=(ph==6)|((ph==0)&(f<.15))
        finger=torch.where(drive,(t[:,5:10]*MAX_DRIVE-d)/MAX_DELTA,.0004*(t[:,:5]*FORCE_TARGET_SCALE-f)/MAX_DELTA).clamp(-1,1)
        return torch.cat([finger,t[:,10:11]],1)

class Policy:
    def __init__(self,m):self.model=m
    def target(self,o):
        with torch.inference_mode():
            i={k:torch.from_numpy(o[k]).unsqueeze(0) for k in KEYS}
            return self.model(i)[0].cpu().numpy()
    def predict(self,o):return servo(o,self.target(o))

def gather(out,episodes=80,seed=TRAIN_SEED,release_force=5.5,release_compensation=0.):
    rng=np.random.default_rng(seed);states=[];targets=[];actions=[];runs=[]
    e=FiveWristEnv()
    for i in range(episodes):
        scenario=sample_easy(rng) if i<round(episodes*.8) else sample_scenario(rng)
        angle=ANGLES[i%len(ANGLES)];s=int(rng.integers(2**31))
        o,_=e.reset(seed=s,options={"scenario":scenario,"angle_deg":angle});done=False
        steps=0
        while not done:
            target=teacher_targets(o,release_force,release_compensation);a=servo(o,target)
            states.append(o);targets.append(target);actions.append(a)
            # Small recovery perturbations while teacher retains supervision;
            # wrist cannot move outside ROTATE due to independent action guard.
            u=a if i%3==0 or rng.random()>.10 else np.clip(a+rng.normal(0,.12,6),-1,1).astype(np.float32)
            o,r,done,_,info=e.step(u);steps+=1
        runs.append({"seed":s,"angle_deg":angle,"scenario":scenario.json(),"success":bool(info["is_success"]),
                     "steps":steps,"failure_reason":info["failure_reason"],"commands":info["completed_goals"]})
        if (i+1)%10==0:print("demo",i+1,"success",sum(r["success"] for r in runs),"transitions",len(states),flush=True)
    e.close()
    data={k:np.stack([o[k] for o in states]).astype(np.float32) for k in KEYS}
    data["target"]=np.stack(targets);data["action"]=np.stack(actions)
    np.savez_compressed(out/"demonstrations.npz",**data)
    json_write(out/"demonstrations.json",{"seed":seed,"release_force_N":release_force,"release_compensation_N":release_compensation,"episodes":episodes,"transitions":len(actions),"rollouts":runs,
        "sha256":sha256(out/"demonstrations.npz")})
    return data

def train(out,data,epochs=60,seed=TRAIN_SEED,release_force=5.5,release_compensation=0.):
    torch.set_num_threads(2);torch.manual_seed(seed);rng=np.random.default_rng(seed)
    m=FiveTargetNet();opt=torch.optim.Adam(m.parameters(),lr=.003)
    # Wrist rate gain receives a faster learning rate than residual network.
    opt=torch.optim.Adam([{"params":[p for n,p in m.named_parameters() if n!="wrist_gain"],"lr":.002},
                         {"params":[m.wrist_gain],"lr":.02}])
    n=len(data["action"]);history=[]
    for epoch in range(epochs):
        losses=[]
        for ids in np.array_split(rng.permutation(n),max(1,n//128)):
            o={k:torch.from_numpy(data[k][ids]) for k in KEYS}
            y=torch.from_numpy(data["target"][ids]);a=torch.from_numpy(data["action"][ids])
            pred=m(o);act=m.action(o)
            loss=6*(pred[:,:10]-y[:,:10]).square().mean()+4*(pred[:,10]-y[:,10]).square().mean()+(act-a).square().mean()
            opt.zero_grad();loss.backward();opt.step()
            losses.append(float(loss.detach()))
        history.append(float(np.mean(losses)))
        if (epoch+1)%10==0:print("epoch",epoch+1,"loss",history[-1],"wrist_gain",float(m.wrist_gain.detach()),flush=True)
    torch.save(m.state_dict(),out/"policy.pt")
    json_write(out/"training.json",{"seed":seed,"release_force_N":release_force,"release_compensation_N":release_compensation,"epochs":epochs,"transitions":n,"first_loss":history[0],
        "last_loss":history[-1],"loss_history":history,"wrist_gain":float(m.wrist_gain.detach()),
        "model_sha256":sha256(out/"policy.pt"),"provenance":provenance()})
    return m

def build_cases(suite,seed):
    rng=np.random.default_rng(seed)
    n={"dev":12,"nominal":20,"stress":10}[suite]
    scenarios=fixture_scenarios(seed,6) if suite=="stress" else [(f"{suite}_{i:03d}",sample_easy(rng)) for i in range(n)]
    return [(case,s,ANGLES[i%len(ANGLES)],seed+i) for i,(case,s) in enumerate(scenarios)]
def assess_shard(args):
    cases,model_path,prior_path,release_force,release_compensation=args
    torch.set_num_threads(1)
    m=FiveTargetNet();m.load_state_dict(torch.load(model_path,map_location="cpu",weights_only=True));m.eval();p=Policy(m)
    prior=None
    if prior_path is not None:
        q=FiveTargetNet();q.load_state_dict(torch.load(prior_path,map_location="cpu",weights_only=True));q.eval();prior=Policy(q)
    out=[]
    methods=("teacher","learned","prior_learned") if prior else ("teacher","learned")
    for name in methods:
        e=FiveWristEnv()
        for case,scenario,angle,seed in cases:
            o,_=e.reset(seed=seed,options={"scenario":scenario,"angle_deg":angle});done=False
            actions=0;infer_time=0.
            while not done:
                t0=time.perf_counter();a=servo(o,teacher_targets(o,release_force,release_compensation)) if name=="teacher" else (prior if name=="prior_learned" else p).predict(o);infer_time+=time.perf_counter()-t0
                o,r,done,_,info=e.step(a);actions+=1
            commands=info["completed_goals"];success=bool(info["is_success"] and len(commands)==4)
            out.append({"method":name,"case":case,"scenario":scenario.json(),"angle_deg":angle,"success":success,
                "failure_reason":info["failure_reason"],"completion_s":round(sum(c["completion_s"] for c in commands),6) if success else None,
                "drop":any(c["drop"] for c in commands),"unsafe":any(c["unsafe"] for c in commands),
                "max_peak_normal_N":max(c["peak_normal_N"] for c in commands),"mean_inference_ms":infer_time*1000/actions,
                "commands":commands})
        e.close()
    return out

def assess(out,model_path,suite,seed,workers=4,prior_path=None,release_force=5.5,release_compensation=0.):
    cases=build_cases(suite,seed);args=[(cases[i:i+4],model_path,prior_path,release_force,release_compensation) for i in range(0,len(cases),4)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows=[r for shard in pool.map(assess_shard,args) for r in shard]
    summary=[]
    for method in (("teacher","learned","prior_learned") if prior_path else ("teacher","learned")):
        group=[r for r in rows if r["method"]==method];wins=[r for r in group if r["success"]]
        times=[r["completion_s"] for r in wins];reasons={}
        for r in group:
            if not r["success"]:reasons[r["failure_reason"] or "unknown"]=reasons.get(r["failure_reason"] or "unknown",0)+1
        cmdstats={}
        for g in GOALS:
            commands=[c for r in group for c in r["commands"] if c["goal"]==g and c["is_success"]]
            cmdstats[g]={"successes":len(commands),"denominator":len(group),
                "median_s":float(np.median([c["completion_s"] for c in commands])) if commands else None,
                "p95_s":float(np.percentile([c["completion_s"] for c in commands],95)) if commands else None}
            if g=="ROTATE" and commands:
                cmdstats[g]["median_object_error_deg"]=float(np.median([c["object_goal_error_deg"] for c in commands]))
                cmdstats[g]["median_local_drift_mm"]=float(np.median([c["local_drift_mm"] for c in commands]))
        summary.append({"method":method,"cases":len(group),"sequence_success":len(wins),
            "seq_median_s":float(np.median(times)) if times else None,"seq_p95_s":float(np.percentile(times,95)) if times else None,
            "drops":sum(r["drop"] for r in group),"unsafe":sum(r["unsafe"] for r in group),
            "median_peak_normal_N":float(np.median([r["max_peak_normal_N"] for r in group])),
            "median_inference_ms":float(np.median([r["mean_inference_ms"] for r in group])),
            "commands":cmdstats,"reasons":reasons})
    gates={r["method"]:r["sequence_success"]>=.8*r["cases"] and r["drops"]==0 and r["unsafe"]==0 for r in summary}
    json_write(out,{"suite":suite,"seed":seed,"model_sha256":sha256(model_path),"prior_model_sha256":sha256(prior_path) if prior_path else None,"release_force_N":release_force,"release_compensation_N":release_compensation,"summary":summary,"gates":gates,"results":rows,
                    "notes":"All four stages in order; denominator includes failures before later stage; wrist rate learned, lift stage scripted; no real hardware."})
    print(json.dumps({"summary":summary,"gates":gates},indent=2),flush=True)
    return gates

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--train",action="store_true");p.add_argument("--suite",choices=["dev","nominal","stress"])
    p.add_argument("--episodes",type=int,default=80);p.add_argument("--epochs",type=int,default=60)
    p.add_argument("--workers",type=int,default=4);p.add_argument("--smoke",action="store_true")
    p.add_argument("--train-seed",type=int,default=TRAIN_SEED);p.add_argument("--seed",type=int)
    p.add_argument("--release-force",type=float,default=5.5);p.add_argument("--release-compensation",type=float,default=0.)
    p.add_argument("--compare",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    if not 5.5<=a.release_force<=7. or not 0<=a.release_compensation<=.5:raise ValueError("unsupported release targets")
    if a.train:
        if provenance()["git_dirty"] and not a.smoke:raise RuntimeError("commit source before training")
        if (a.out/"policy.pt").exists():raise FileExistsError("policy exists")
        start=time.monotonic()
        if (a.out/"demonstrations.npz").exists():
            with np.load(a.out/"demonstrations.npz",allow_pickle=False) as z:data=dict(z)
        else:data=gather(a.out,a.episodes,a.train_seed,a.release_force,a.release_compensation)
        train(a.out,data,a.epochs,a.train_seed,a.release_force,a.release_compensation)
        print("trained",len(data["action"]),"transitions",round(time.monotonic()-start,2),"seconds",flush=True)
    if a.suite:
        out=a.out/f"{a.suite}_evaluation.json"
        if out.exists():raise FileExistsError(out)
        assess(out,a.out/"policy.pt",a.suite,a.seed if a.seed is not None else {"dev":DEV_SEED,"nominal":NOMINAL_SEED,"stress":STRESS_SEED}[a.suite],a.workers,a.compare,a.release_force,a.release_compensation)
if __name__=="__main__":main()
