"""Durable segmented 50k-step per-modality experiment; checkpoint recovery makes cloud leases safe."""
from __future__ import annotations
import argparse,json,os,subprocess,sys,time,zipfile
from pathlib import Path
from .common import json_write,provenance,sha256

MODALITIES=("vision_force","force","vision","semantic_force","semantic")
BASE_SEED=42
EVAL_SEED=10001
CONFIG=Path(__file__).resolve().parents[1]/"configs/sac.toml"

def load(path):
    return json.loads(Path(path).read_text())

def atomic_json(path,data):
    path=Path(path);tmp=path.with_suffix(".tmp")
    json_write(tmp,data);tmp.replace(path)

def launch(cmd,log):
    log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
    print("Starting", " ".join(map(str,cmd)),flush=True)
    with log.open("w") as f:
        subprocess.run([sys.executable,"-u","-m",*map(str,cmd)],stdout=f,stderr=subprocess.STDOUT,check=True)

def make_snapshot(root,state,out):
    """Versioned model+replay of the current stage and all small reports. No old large replays."""
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix(".tmp")
    include={str(Path(v["latest"]) / f) for v in state["modes"].values() if v.get("latest")
             for f in ("model.zip","replay.pkl") if (root/v["latest"]/f).exists() and (f!="replay.pkl" or v["steps"]<state["target"])}
    with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
        for p in sorted(root.rglob("*")):
            if not p.is_file():continue
            rel=p.relative_to(root).as_posix()
            if p==out or p==tmp:continue
            if p.name in ("model.zip","replay.pkl") and rel not in include:continue
            if "/checkpoints/" in "/"+rel or p.name.startswith("events.out.tfevents"):continue
            # Retain configs, result/evaluation reports, monitor CSV and console logs.
            if p.suffix not in (".json",".csv",".txt",".log",".md",".zip",".pkl"):continue
            z.write(p,rel,compress_type=zipfile.ZIP_STORED if p.suffix==".zip" else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() is not None:raise RuntimeError("Checkpoint archive CRC failure.")
        assert "state.json" in z.namelist()
    tmp.replace(out)
    print("Snapshot",out,out.stat().st_size,"bytes SHA256",sha256(out),flush=True)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state-dir",type=Path,required=True)
    p.add_argument("--snapshot",type=Path,required=True)
    p.add_argument("--segment-steps",type=int,default=2500)
    p.add_argument("--target",type=int,default=50000)
    p.add_argument("--device",default="cpu")
    p.add_argument("--modes",default="vision_force,force,vision",help="Mode order; cannot change on resume")
    a=p.parse_args(argv);root=a.state_dir.resolve();root.mkdir(parents=True,exist_ok=True)
    state_path=root/"state.json"
    modes=a.modes.split(",")
    if any(m not in MODALITIES for m in modes) or len(set(modes))!=len(modes) or a.segment_steps<=0 or a.segment_steps%4 or a.target%4:
        raise ValueError("Mode list must be unique and step counts positive multiples of four.")
    src=provenance()
    if src["git_dirty"]:raise RuntimeError("Commit source changes before formal experiment.")
    config_hash=sha256(CONFIG)
    if state_path.exists():
        state=load(state_path)
        if state["config_sha256"]!=config_hash or state["source_commit"]!=src["git_commit"] or state["target"]!=a.target or state["mode_order"]!=modes:
            raise RuntimeError("Source/config/target/mode order mismatch; do not mix experiments.")
    else:
        state={"source_commit":src["git_commit"],"config_sha256":config_hash,"target":a.target,
               "mode_order":modes,"train_seed_base":BASE_SEED,"evaluation_seed":EVAL_SEED,"status":"running",
               "modes":{m:{"steps":0,"segments":0,"latest":None,"evaluation":None} for m in modes}}
        atomic_json(state_path,state)
    # Evaluation fixtures are fixed before training and not used for tuning.
    for method in ("fixed","force","noop"):
        dst=root/"baselines"/method
        if not (dst/"evaluation.json").exists():
            if dst.exists() and any(dst.iterdir()):raise RuntimeError(f"Incomplete baseline {dst}; inspect before retry.")
            launch(["openhand_rl.evaluate","--method",method,"--seed",EVAL_SEED,"--episodes",6,"--out",dst],root/"baselines"/f"{method}.log")
    for mode in modes:
        rec=state["modes"][mode]
        if rec["steps"]>=a.target and rec["evaluation"] is None:
            dst=root/"eval"/mode
            if not (dst/"evaluation.json").exists():
                if dst.exists() and any(dst.iterdir()):raise RuntimeError(f"Incomplete evaluation {dst}; inspect before retry.")
                launch(["openhand_rl.evaluate","--method","sac","--run-dir",root/rec["latest"],"--seed",EVAL_SEED,"--episodes",6,"--device",a.device,"--out",dst],root/"eval"/f"{mode}.log")
            rec["evaluation"]=str(dst.relative_to(root)/"evaluation.json")
            atomic_json(state_path,state)
    chosen=next((m for m in modes if state["modes"][m]["steps"]<a.target),None)
    if chosen is None:
        state["status"]="complete";atomic_json(state_path,state);make_snapshot(root,state,a.snapshot);return
    rec=state["modes"][chosen];remaining=a.target-rec["steps"];count=min(remaining,a.segment_steps)
    idx=rec["segments"]+1;seed=BASE_SEED+idx-1
    start_steps=rec["steps"];run=root/"segments"/chosen/f"segment-{idx:03d}"
    # Do not overwrite an incomplete attempt; preserve it and use a separate suffix.
    attempt=0
    while run.exists() and not (run/"result.json").exists():
        attempt+=1;run=root/"segments"/chosen/f"segment-{idx:03d}-retry-{attempt:02d}"
    if not (run/"result.json").exists():
        cmd=["openhand_rl.train","--config",CONFIG,"--mode",chosen,"--steps",count,
             "--seed",seed,"--checkpoint-freq",0,"--save-replay","--device",a.device,"--out",run]
        if rec["latest"] is not None:
            prior=root/rec["latest"]
            if not (prior/"replay.pkl").exists() or sha256(prior/"model.zip")!=rec["model_sha256"]:
                raise RuntimeError("Previous trusted checkpoint or replay missing; cannot silently resume.")
            cmd.extend(["--resume",prior/"model.zip"])
        launch(cmd,root/"console"/f"{chosen}-{idx:03d}-{attempt:02d}.log")
    result=load(run/"result.json")
    if result["steps"]!=start_steps+count or sha256(run/"model.zip")!=result["model_sha256"] or not (run/"replay.pkl").exists():
        raise RuntimeError("Unexpected checkpoint step count, hash or replay.")
    if rec["latest"] is not None:
        cfg=load(run/"run_config.json")
        if cfg.get("resume_checkpoint_sha256")!=rec["model_sha256"] or not cfg.get("resume_replay_present"):
            raise RuntimeError("Checkpoint resume metadata mismatch.")
    previous=rec.get("latest")
    rec.update({"steps":result["steps"],"segments":idx,"latest":str(run.relative_to(root)),
                "optimizer_updates":result["optimizer_updates"],"model_sha256":result["model_sha256"],
                "last_segment_seconds":result["seconds"],"last_seed":seed})
    atomic_json(state_path,state)
    # Persist a valid archive immediately; next scheduled wake evaluates completed stage
    # / starts the next modality. The previous replay remains in local scratch until
    # the new checkpoint exists and has passed archive checks.
    make_snapshot(root,state,a.snapshot)
    if previous is not None:
        (root/previous/"replay.pkl").unlink(missing_ok=True)
    print(json.dumps(state,indent=2),flush=True)

if __name__=="__main__":main()
