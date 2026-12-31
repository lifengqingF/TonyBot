"""V4 learned goal-conditioned force/drive targets + bounded motor servo.

Unlike unconstrained SAC motor increments, the learned policy predicts targets
from explicit goal/phase, six-view semantics and measured force/proprioception.
An analytic low-level servo handles the motor's existing actuator constraints.
The scripted stage and task success predicates are exactly V3 GoalEnv.
"""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch
from torch import nn
from .goal_env import GoalEnv,GOALS,PHASES,InvalidStart,expert
from .model import Scenario,MAX_DRIVE,sample_scenario
from .env import MAX_DELTA
from .common import provenance,sha256,json_write
from .goal_nominal import nominal_cases
from .evaluate import fixture_scenarios

# Distinct development/teach/validation seeds. Final nominal seed preregistered.
TRAIN_SEED=8401
DEV_SEED=8441
FINAL_NOMINAL_SEED=20270102
FINAL_STRESS_SEED=20002
GAIN=.0004/MAX_DELTA
INPUT_KEYS=("goal","phase","proprio","force_history","semantics")

def servo_numpy(o,target):
    """Force servo except initial contact approach and confirmed supported release.
    Both desired force and drive targets come from the learned model or teacher.
    Physical command increment and tension bounds still come from GoalEnv.
    """
    f=float(np.sum(o["force_history"][-9:-5])*12.)
    d=float(o["proprio"][1])*MAX_DRIVE
    phase=int(np.argmax(o["phase"]))
    return np.array([np.clip((float(target[1])*.020-d)/MAX_DELTA if phase==4 or (phase==0 and f<1.)
                              else GAIN*(float(target[0])*12.-f),-1.,1.)],np.float32)

def teacher_target(o,release_force=6.5):
    g=int(np.argmax(o["goal"])); phase=int(np.argmax(o["phase"]))
    # Dev sweep indicated 4.5 N while grasping, 6.5 N in long hold/lowering.
    # Semantic downward motion feeds a bounded corrective target during HOLD.
    # Each front view's projected vertical relative center is semantic index 2;
    # history contains two frames with default 6x49 layout.
    sem=o["semantics"]; dz=float((sem[294+2]-sem[2])*.15)
    correction=.25*float(np.clip(-dz/.0004,0,1)) if g==1 else 0.
    force=4.5 if g==0 else 6.5+correction if g==1 else release_force
    return np.array([force/12.,0. if phase==4 else .016/.020],dtype=np.float32)

class TargetNet(nn.Module):
    def __init__(self):
        super().__init__()
        # Explicit per goal/phase learned embedding; the small residual network
        # includes all six-view frames and sensor measurements.
        self.context=nn.Linear(15,2,bias=False)
        self.residual=nn.Sequential(nn.Linear(5+36+588,32),nn.LayerNorm(32),nn.ReLU(),nn.Linear(32,2),nn.Tanh())
        nn.init.zeros_(self.context.weight);nn.init.zeros_(self.residual[-2].weight);nn.init.zeros_(self.residual[-2].bias)
    def forward(self,o):
        pair=(o["goal"].unsqueeze(2)*o["phase"].unsqueeze(1)).flatten(1)
        residual=self.residual(torch.cat([o["proprio"],o["force_history"],o["semantics"]],dim=1))
        raw=.5+self.context(pair)+.05*residual
        return raw.clamp(0.,1.)
    def action(self,o):
        t=self(o);f=o["force_history"][:,-9:-5].sum(1)*12.
        d=o["proprio"][:,1]*MAX_DRIVE
        phase=o["phase"].argmax(1)
        use_drive=(phase==4)|((phase==0)&(f<1.))
        return torch.where(use_drive,(t[:,1]*.020-d)/MAX_DELTA,GAIN*(t[:,0]*12.-f)).clamp(-1.,1.).unsqueeze(1)

class HybridPolicy:
    def __init__(self,model):self.model=model
    def predict(self,o,deterministic=True):
        with torch.inference_mode():
            x={k:torch.from_numpy(o[k]).unsqueeze(0) for k in INPUT_KEYS}
            t=self.model(x)[0].numpy()
        return servo_numpy(o,t),None

def sample_easy(rng):
    return Scenario(friction=float(rng.uniform(.75,1.05)),mass=float(rng.uniform(.075,.125)),
        radius=float(rng.uniform(.029,.031)),offset_x=float(rng.uniform(-.001,.001)),
        offset_y=float(rng.uniform(-.001,.001)),force_noise=.015)

def gather(out,episodes_per_goal=30,train_seed=TRAIN_SEED,release_force=6.5):
    """Demonstrate all goals/sequences and collect recovery-state teacher labels.
    A small exploratory perturbation is used on some rollouts. Failed rollouts
    provide corrective targets only at actually observed states (no fake poses).
    """
    rng=np.random.default_rng(train_seed); observations=[];labels=[];action_labels=[];runs=[]
    for name in (*GOALS,"SEQUENCE"):
        e=GoalEnv(sequence=name=="SEQUENCE",default_goal=None if name=="SEQUENCE" else name)
        for i in range(episodes_per_goal):
            s=sample_easy(rng) if i<round(episodes_per_goal*.8) else sample_scenario(rng)
            seed=int(rng.integers(2**31))
            try:o,_=e.reset(seed=seed,options={"goal":"GRASP" if name=="SEQUENCE" else name,"scenario":s})
            except InvalidStart:
                runs.append({"goal":name,"success":False,"reason":"invalid_start","transitions":0});continue
            steps=0;done=False
            while not done:
                target=teacher_target(o,release_force);a=servo_numpy(o,target)
                observations.append(o);labels.append(target);action_labels.append(a)
                # DAgger-like perturbed states, labeled with feedback teacher.
                # Never perturb supported open gate into a different phase.
                drive=a if i%3==0 or rng.random()>.12 else np.clip(a+rng.normal(0,.20,1),-1,1).astype(np.float32)
                o,r,done,_,info=e.step(drive);steps+=1
            runs.append({"goal":name,"success":bool(info["is_success"]),"reason":info["failure_reason"],"transitions":steps,
                         "commands":info["completed_goals"]})
        e.close()
    arr={k:np.stack([o[k] for o in observations]).astype(np.float32) for k in INPUT_KEYS}
    arr["target"]=np.stack(labels);arr["action"]=np.stack(action_labels)
    np.savez_compressed(out/"demonstrations.npz",**arr)
    json_write(out/"demonstrations.json",{"seed":train_seed,"release_force_N":release_force,"rollouts":runs,"transitions":len(labels),
               "sha256":sha256(out/"demonstrations.npz")})
    return arr

def train(out,data,epochs=60,train_seed=TRAIN_SEED,release_force=6.5):
    rng=np.random.default_rng(train_seed);torch.manual_seed(train_seed);torch.set_num_threads(2)
    m=TargetNet();opt=torch.optim.Adam(m.parameters(),lr=.002)
    n=len(data["action"]);history=[]
    # Stratification via permutation of all samples; train target loss as well
    # as action error so the policy learns target semantics even when saturated.
    for epoch in range(epochs):
        mse=[]
        for ix in np.array_split(rng.permutation(n),max(1,n//128)):
            o={k:torch.from_numpy(data[k][ix]) for k in INPUT_KEYS}
            target=torch.from_numpy(data["target"][ix]);a=torch.from_numpy(data["action"][ix])
            pred=m(o);act=m.action(o)
            loss=6*(pred-target).square().mean()+(act-a).square().mean()
            opt.zero_grad();loss.backward();opt.step()
            mse.append(float(loss.detach()))
        history.append(float(np.mean(mse)))
    # Save state_dict only, load with weights_only.
    torch.save(m.state_dict(),out/"policy.pt")
    json_write(out/"training.json",{"seed":train_seed,"release_force_N":release_force,"epochs":epochs,"transitions":n,"first_loss":history[0],
        "last_loss":history[-1],"loss_history":history,"model_sha256":sha256(out/"policy.pt"),"provenance":provenance()})
    return m

def eval_shard(args):
    import torch
    torch.set_num_threads(1)
    cases,seed,policy_path,methods,release_force,compare_path=args
    m=TargetNet();m.load_state_dict(torch.load(policy_path,map_location="cpu",weights_only=True));m.eval()
    policy=HybridPolicy(m)
    compare=None
    if compare_path is not None:
        b=TargetNet();b.load_state_dict(torch.load(compare_path,map_location="cpu",weights_only=True));b.eval();compare=HybridPolicy(b)
    rows=[]
    for method in methods:
        for name in (*GOALS,"SEQUENCE"):
            e=GoalEnv(sequence=name=="SEQUENCE",default_goal=None if name=="SEQUENCE" else name)
            for i,(case,s) in enumerate(cases):
                try:o,_=e.reset(seed=seed+i,options={"scenario":s,"goal":"GRASP" if name=="SEQUENCE" else name})
                except InvalidStart:
                    rows.append({"method":method,"goal":name,"case":case,"success":False,"reason":"invalid_start",
                                 "completion_s":None,"drop":False,"unsafe":False,"peak_normal_N":None,"commands":[]});continue
                done=False
                while not done:
                    if method=="hybrid":a=policy.predict(o)[0]
                    elif method=="prior_hybrid":a=compare.predict(o)[0]
                    elif method=="teacher":a=servo_numpy(o,teacher_target(o,release_force))
                    else:a=expert(e,o,method)
                    o,r,done,_,info=e.step(a)
                cmds=info["completed_goals"];ok=bool(info["is_success"] and (name!="SEQUENCE" or len(cmds)==3))
                rows.append({"method":method,"goal":name,"case":case,"success":ok,"reason":info["failure_reason"],
                           "completion_s":round(sum(c["completion_s"] for c in cmds),6) if ok else None,
                           "drop":any(c["drop"] for c in cmds),"unsafe":any(c["unsafe"] for c in cmds),
                           "peak_normal_N":max(c["peak_normal_N"] for c in cmds),
                           "max_hold_drift_m":max(c["hold_drift_m"] for c in cmds),
                           "commands":cmds})
            e.close()
    return rows

def assess(out,model_path,suite,seed,workers=4,release_force=6.5,compare_path=None):
    if suite=="nominal":cases=nominal_cases(seed)
    elif suite=="stress":cases=fixture_scenarios(seed,6)
    else:
        rng=np.random.default_rng(seed)
        cases=[(f"dev_{i:03d}",sample_easy(rng)) for i in range(12)]
    methods=("fixed","force","teacher","hybrid")+("prior_hybrid",) if compare_path is not None else ("fixed","force","teacher","hybrid")
    args=[(cases[i:i+5],seed+i,model_path,methods,release_force,compare_path) for i in range(0,len(cases),5)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results=[r for shard in pool.map(eval_shard,args) for r in shard]
    summary=[]
    for m in methods:
        for g in (*GOALS,"SEQUENCE"):
            rows=[r for r in results if r["method"]==m and r["goal"]==g];assert len(rows)==len(cases)
            wins=[r for r in rows if r["success"]];times=[r["completion_s"] for r in wins];reasons={}
            for r in rows:
                if not r["success"]:reasons[r["reason"] or "unknown"]=reasons.get(r["reason"] or "unknown",0)+1
            forces=[r["peak_normal_N"] for r in rows if r["peak_normal_N"] is not None]
            summary.append({"method":m,"goal":g,"n":len(rows),"wins":len(wins),"median_s":float(np.median(times)) if times else None,
                 "p95_s":float(np.percentile(times,95)) if times else None,
                 "median_peak_force_N":float(np.median(forces)) if forces else None,
                 "drops":sum(r["drop"] for r in rows),"unsafe":sum(r["unsafe"] for r in rows),"reasons":reasons})
    gates={m:all(r["wins"]>=.8*r["n"] and r["drops"]==0 and r["unsafe"]==0 for r in summary if r["method"]==m) for m in methods}
    report={"suite":suite,"seed":seed,"model_sha256":sha256(model_path),"compare_sha256":sha256(compare_path) if compare_path else None,"release_force_N":release_force,"summary":summary,"gates":gates,
            "scenarios":[{"id":n,"scenario":s.json()} for n,s in cases],"results":results}
    json_write(out,report);print(json.dumps({"summary":summary,"gates":gates}),flush=True)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--train",action="store_true");p.add_argument("--suite",choices=["dev","nominal","stress"])
    p.add_argument("--episodes",type=int,default=30);p.add_argument("--epochs",type=int,default=60)
    p.add_argument("--workers",type=int,default=4);p.add_argument("--smoke",action="store_true")
    p.add_argument("--release-force",type=float,default=6.5);p.add_argument("--train-seed",type=int,default=TRAIN_SEED)
    p.add_argument("--seed",type=int);p.add_argument("--compare",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    if not 4.5<=a.release_force<=6.5:raise ValueError("release target outside validated development interval")
    if a.train:
        if (a.out/"policy.pt").exists():raise FileExistsError("preserve existing policy")
        if provenance()["git_dirty"] and not a.smoke:raise RuntimeError("commit source before training")
        start=time.monotonic()
        if (a.out/"demonstrations.npz").exists():
            with np.load(a.out/"demonstrations.npz",allow_pickle=False) as z:data=dict(z)
        else:data=gather(a.out,a.episodes,a.train_seed,a.release_force)
        train(a.out,data,a.epochs,a.train_seed,a.release_force)
        print("trained",len(data["action"]),"transitions",round(time.monotonic()-start,2),"s",flush=True)
    if a.suite:
        out=a.out/f"{a.suite}_evaluation.json"
        if out.exists():raise FileExistsError(out)
        assess(out,a.out/"policy.pt",a.suite,a.seed if a.seed is not None else {"dev":DEV_SEED,"nominal":FINAL_NOMINAL_SEED,"stress":FINAL_STRESS_SEED}[a.suite],a.workers,a.release_force,a.compare)
if __name__=="__main__":main()
