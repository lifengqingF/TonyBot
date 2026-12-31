"""Resumable V3 semantic-force goal SAC with expert actor initialization/regularization."""
from __future__ import annotations
import argparse, json, os, time, zipfile
from pathlib import Path
import numpy as np
import torch
from stable_baselines3 import SAC
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.logger import configure
from .features import SharedCameraEncoder
from .goal_env import GoalEnv, GOALS, expert, InvalidStart
from .common import provenance, json_write, sha256
from .evaluate import fixture_scenarios

CONFIG={"version":1,"seed_base":60,"demo_seed":5077,"demo_target_per_goal":18,
        "demo_attempts_per_goal":60,"bc_epochs":24,"bc_batch":128,"bc_weight":3.,
        "sac":{"learning_rate":.0003,"buffer_size":12000,"learning_starts":512,
        "batch_size":128,"gamma":.99,"tau":.005,"train_freq":4,"gradient_steps":1,
        "ent_coef":"auto"},"sequence_probability":.12,"heldout_seed":10001}
def curriculum(steps):
    return "easy" if steps<10000 else "mixed" if steps<30000 else "full"

class GoalSAC(SAC):
    """SAC with an auxiliary expert action regression step, using successful demos only."""
    def set_demo(self, data, seed):
        self.demo={k: np.asarray(v) for k,v in data.items()}
        self.demo_rng=np.random.default_rng(seed)
    def _excluded_save_params(self):
        return super()._excluded_save_params()+["demo","demo_rng"]
    def bc_step(self,batch=128,weight=1.):
        ids=self.demo_rng.integers(0,len(self.demo["action"]),size=batch)
        obs={k:torch.as_tensor(v[ids],device=self.device) for k,v in self.demo.items() if k!="action"}
        target=torch.as_tensor(self.demo["action"][ids],device=self.device)
        pred=self.actor(obs,deterministic=True)
        loss=(pred-target).square().mean()
        self.actor.optimizer.zero_grad()
        (weight*loss).backward()
        torch.nn.utils.clip_grad_norm_(self.actor.parameters(),10.)
        self.actor.optimizer.step()
        return float(loss.detach())
    def train(self,gradient_steps,batch_size=64):
        super().train(gradient_steps,batch_size)
        if hasattr(self,"demo"):
            losses=[self.bc_step(batch=batch_size,weight=CONFIG["bc_weight"]) for _ in range(gradient_steps)]
            if losses:self.logger.record("train/demo_bc_loss",float(np.mean(losses)))

def collect_demos(path):
    env=GoalEnv(curriculum="easy")
    rng=np.random.default_rng(CONFIG["demo_seed"]);states=[];actions=[];metadata={}
    try:
        for goal in GOALS:
            wins=attempts=0
            reasons={}
            while wins<CONFIG["demo_target_per_goal"] and attempts<CONFIG["demo_attempts_per_goal"]:
                attempts+=1
                try:o,_=env.reset(seed=int(rng.integers(2**31)),options={"goal":goal})
                except InvalidStart:
                    reasons["invalid_start"]=reasons.get("invalid_start",0)+1;continue
                trace=[];done=False
                while not done:
                    a=expert(env,o,"fixed" if attempts%2 else "force")
                    nxt,rew,done,_,info=env.step(a)
                    trace.append((o,a));o=nxt
                if info["is_success"]:
                    wins+=1
                    states.extend(s for s,a in trace);actions.extend(a for s,a in trace)
                else:
                    reason=info["failure_reason"];reasons[reason]=reasons.get(reason,0)+1
            metadata[goal]={"attempts":attempts,"successes":wins,"failure_reasons":reasons}
            if wins<3:raise RuntimeError(f"Not enough physical successful demos for {goal}: {metadata}")
    finally:env.close()
    data={k:np.stack([s[k] for s in states]).astype(np.float32) for k in states[0]}
    data["action"]=np.stack(actions).astype(np.float32)
    np.savez_compressed(path,**data)
    return data,{"goals":metadata,"transitions":len(actions),"sha256":sha256(path)}

def report_eval(model,output, seed=10001, bc_model=None):
    """Independent matched cases; report invalid preconditions and failures explicitly."""
    results=[]
    methods=("fixed","force","goal_bc","goal_sac") if bc_model is not None else ("fixed","force","goal_sac")
    for method in methods:
        for goal in (*GOALS,"SEQUENCE"):
            env=GoalEnv(curriculum="full",sequence=goal=="SEQUENCE",default_goal=None if goal=="SEQUENCE" else goal)
            for i,(case,s) in enumerate(fixture_scenarios(seed,6)):
                try:
                    o,_=env.reset(seed=seed+i,options={"scenario":s,"goal":"GRASP" if goal=="SEQUENCE" else goal})
                except InvalidStart:
                    results.append({"method":method,"goal":goal,"case":case,"success":False,"reason":"invalid_start",
                                    "completion_s":None,"drop":False,"unsafe":False,"peak_normal_N":None,"max_slip_m":None,"command_results":[]})
                    continue
                done=False
                while not done:
                    a=(model if method=="goal_sac" else bc_model).predict(o,deterministic=True)[0] if method in ("goal_sac","goal_bc") else expert(env,o,method)
                    o,r,done,_,info=env.step(a)
                cmds=info["completed_goals"]
                ok=bool(info["is_success"] and (goal!="SEQUENCE" or len(cmds)==3))
                times=[x["completion_s"] for x in cmds]
                row={"method":method,"goal":goal,"case":case,"success":ok,"reason":info["failure_reason"],
                    "completion_s":round(sum(times),6) if ok else None,
                    "drop":any(x["drop"] for x in cmds),"unsafe":any(x["unsafe"] for x in cmds),
                    "peak_normal_N":max((x["peak_normal_N"] for x in cmds),default=0),
                    "max_slip_m":max((x["max_slip_m"] for x in cmds),default=0),
                    "max_hold_drift_m":max((x["hold_drift_m"] for x in cmds),default=0),
                    "command_results":cmds}
                results.append(row)
            env.close()
    summary=[]
    for m in methods:
        for g in (*GOALS,"SEQUENCE"):
            rows=[x for x in results if x["method"]==m and x["goal"]==g]
            wins=[x for x in rows if x["success"]];times=[x["completion_s"] for x in wins]
            reasons={}
            for x in rows:
                if not x["success"]:
                    k=x["reason"] or "unknown";reasons[k]=reasons.get(k,0)+1
            forces=[x["peak_normal_N"] for x in rows if x["peak_normal_N"] is not None]
            summary.append({"method":m,"goal":g,"cases":len(rows),"successes":len(wins),
                "median_success_s":float(np.median(times)) if times else None,
                "p95_success_s":float(np.percentile(times,95)) if times else None,
                "median_peak_normal_N":float(np.median(forces)) if forces else None,
                "median_success_hold_drift_mm":float(1000*np.median([x["max_hold_drift_m"] for x in wins])) if wins else None,
                "drops":sum(x["drop"] for x in rows),"unsafe":sum(x["unsafe"] for x in rows),
                "failure_reasons":reasons})
    report={"seed":seed,"summary":summary,"cases":results,
            "notes":"Stage motion scripted; simulation only. Times include scripted stage and hold duration, exclude physical reset preparation and failures. One training seed; p95 descriptive only."}
    json_write(output, report);return report

def snapshot(root,path,state):
    temp=path.with_suffix(".tmp")
    with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        keep=["state.json","config.json","demos.npz","demonstrations.json","evaluation.json","bc_model.zip"]
        for name in keep:
            p=root/name
            if p.exists():z.write(p,p.relative_to(root))
        for f in root.glob("segment-*/result.json"):z.write(f,f.relative_to(root))
        for name in ("model.zip","replay.pkl","episodes.monitor.csv","logs/progress.csv"):
            f=root/state["latest"]/name
            if f.exists():z.write(f,f.relative_to(root))
    with zipfile.ZipFile(temp) as z:
        if z.testzip():raise RuntimeError("snapshot CRC failure")
    os.replace(temp,path)
    print("Snapshot",path,path.stat().st_size,sha256(path))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state-dir",type=Path,required=True);p.add_argument("--snapshot",type=Path,required=True)
    p.add_argument("--segment-steps",type=int,default=5000);p.add_argument("--target",type=int,default=50000)
    p.add_argument("--device",default="cpu");p.add_argument("--smoke",action="store_true")
    a=p.parse_args(argv);root=a.state_dir.resolve();root.mkdir(parents=True,exist_ok=True);a.snapshot.parent.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(2)
    prov=provenance()
    if prov["git_dirty"] and not a.smoke:raise RuntimeError("Commit clean source before training")
    config_path=root/"config.json";sp=root/"state.json"
    if not sp.exists():
        if config_path.exists():
            if json.loads(config_path.read_text())!=CONFIG:raise RuntimeError("config mismatch")
        else:json_write(config_path,CONFIG)
        state={"source_commit":prov["git_commit"],"config_sha256":sha256(config_path),
            "steps":0,"segments":0,"target":a.target,"status":"running","latest":None}
    else:
        state=json.loads(sp.read_text())
        if (state["source_commit"]!=prov["git_commit"] or state["config_sha256"]!=sha256(config_path)
                or json.loads(config_path.read_text())!=CONFIG or state["target"]!=a.target):raise RuntimeError("resume requires pinned source/config/target")
    if state["status"]=="complete":print(state);return
    if state["steps"]>=a.target:
        model=GoalSAC.load(root/state["latest"]/"model.zip",device=a.device)
        bc_model=GoalSAC.load(root/"bc_model.zip",device=a.device)
        report=report_eval(model,root/"evaluation.json",bc_model=bc_model)
        state["status"]="complete";state["eval_sha256"]=sha256(root/"evaluation.json")
        json_write(sp,state);snapshot(root,a.snapshot,state);print(report["summary"]);return
    if (root/"demos.npz").exists() and (root/"demonstrations.json").exists():
        with np.load(root/"demos.npz",allow_pickle=False) as archive:data=dict(archive)
        demo_info=json.loads((root/"demonstrations.json").read_text())
        if sha256(root/"demos.npz")!=demo_info["sha256"]:raise RuntimeError("demo checksum mismatch")
    else:
        data,demo_info=collect_demos(root/"demos.npz");json_write(root/"demonstrations.json",demo_info)
    segment=state["segments"]+1;seed=CONFIG["seed_base"]+segment-1;out=root/f"segment-{segment:03d}"
    if out.exists():raise RuntimeError("incomplete segment exists; preserve it separately then retry")
    out.mkdir();env=GoalEnv(curriculum=curriculum(state["steps"]),sequence_probability=CONFIG["sequence_probability"])
    wrapped=Monitor(env,filename=str(out/"episodes"),info_keywords=("is_success","goal","failure_reason","completion_s","peak_normal_N"))
    start=time.monotonic();bc_initial=None
    try:
        if state["latest"] is None:
            model=GoalSAC("MultiInputPolicy",wrapped,**CONFIG["sac"],device=a.device,seed=seed,
                policy_kwargs={"features_extractor_class":SharedCameraEncoder,"features_extractor_kwargs":{"features_dim":128},"net_arch":[128,128]},verbose=0)
            model.set_demo(data,seed)
            batches=max(1,len(data["action"])//CONFIG["bc_batch"])
            hist=[]
            for _ in range(CONFIG["bc_epochs"] if not a.smoke else 2):
                hist.append(float(np.mean([model.bc_step(CONFIG["bc_batch"]) for _ in range(batches)])))
            bc_initial={"first_epoch_mse":hist[0],"last_epoch_mse":hist[-1]}
            model.save(root/"bc_model.zip")
            bc_initial["model_sha256"]=sha256(root/"bc_model.zip")
        else:
            previous=root/state["latest"];model=GoalSAC.load(previous/"model.zip",env=wrapped,device=a.device)
            if (previous/"replay.pkl").exists():model.load_replay_buffer(previous/"replay.pkl")
            model.set_random_seed(seed);model.set_demo(data,seed)
        model.set_logger(configure(str(out/"logs"),["csv"]))
        model.learn(total_timesteps=min(a.segment_steps,a.target-state["steps"]),reset_num_timesteps=state["steps"]==0,log_interval=1)
        model.save(out/"model.zip")
        model.save_replay_buffer(out/"replay.pkl")
        result={"source_commit":prov["git_commit"],"steps":int(model.num_timesteps),"optimizer_updates":int(model._n_updates),
            "seconds":round(time.monotonic()-start,3),"model_sha256":sha256(out/"model.zip"),
            "seed":seed,"segment":segment,"curriculum":env.curriculum,"bc_initial":bc_initial,"demonstrations":demo_info}
        json_write(out/"result.json",result)
        state.update({"steps":result["steps"],"segments":segment,"latest":out.name,
            "optimizer_updates":result["optimizer_updates"],"model_sha256":result["model_sha256"]})
        json_write(sp,state);snapshot(root,a.snapshot,state);print(result)
    finally:wrapped.close()
if __name__=="__main__":main()
