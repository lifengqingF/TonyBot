"""Train/evaluate a small, reproducible SAC controller in the OpenHand environment."""
from __future__ import annotations
import argparse
from pathlib import Path
import time,tomllib
import torch
from stable_baselines3 import SAC
from stable_baselines3.common.callbacks import CheckpointCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.logger import configure
from .env import OpenHandEnv, MODES
from .features import SharedCameraEncoder
from .common import provenance, sha256, json_write

def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,default=Path(__file__).resolve().parents[1]/"configs/sac.toml")
    p.add_argument("--mode",choices=MODES);p.add_argument("--views",help="Comma-separated camera names")
    for k in ("steps","seed","buffer-size","learning-starts","batch-size","train-freq","gradient-steps","image-size","image-history","torch-threads","checkpoint-freq"):
        p.add_argument("--"+k,type=int)
    p.add_argument("--device",choices=["cpu","cuda","mps","auto"])
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--fixed",action="store_true",help="Use fixed centered scenario instead of randomization.")
    p.add_argument("--no-tensorboard",action="store_true")
    p.add_argument("--resume",type=Path,help="Resume a TRUSTED local model.zip; use matching config.")
    p.add_argument("--save-replay",action="store_true",help="Optional large replay-buffer checkpoint.")
    return p
def resolve(args):
    with args.config.open("rb") as f:cfg=tomllib.load(f)
    ec,sc,rc=(dict(cfg[k]) for k in ("environment","sac","run"))
    for k in ("mode","image_size","image_history"):
        if getattr(args,k) is not None:ec[k]=getattr(args,k)
    if args.views:ec["views"]=args.views.split(",")
    if args.fixed:ec["randomize"]=False
    for k in ("buffer_size","learning_starts","batch_size","train_freq","gradient_steps"):
        if getattr(args,k) is not None:sc[k]=getattr(args,k)
    for k in ("steps","seed","device","torch_threads","checkpoint_freq"):
        if getattr(args,k) is not None:rc[k]=getattr(args,k)
    if args.no_tensorboard:rc["tensorboard"]=False
    if rc["steps"]<=0 or sc["learning_starts"]<0 or sc["buffer_size"]<sc["batch_size"]:
        raise ValueError("Invalid training steps/warm-up/buffer or batch size.")
    return ec,sc,rc
def main(argv=None):
    args=parser().parse_args(argv);ec,sc,rc=resolve(args)
    out=args.out.resolve()
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Choose a new output run folder to preserve existing artifacts: {out}")
    out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(rc["torch_threads"])
    env=OpenHandEnv(**ec);wrapped=Monitor(env,filename=str(out/"episodes"),
        info_keywords=("is_success","peak_normal_N","total_shift_m","hold_max_shift_m"))
    cfg={"environment":ec,"sac":sc,"run":rc,"provenance":provenance()}
    if args.resume is not None:
        cfg["resume_checkpoint_sha256"]=sha256(args.resume)
        cfg["resume_replay_present"]=(args.resume.parent/"replay.pkl").exists()
    json_write(out/"run_config.json",cfg)
    checkpoint_path=out/"checkpoints"
    callback=None
    if rc["checkpoint_freq"]>0:
        callback=CheckpointCallback(save_freq=rc["checkpoint_freq"],save_path=str(checkpoint_path),
                                    name_prefix="sac",save_replay_buffer=args.save_replay)
    start=time.monotonic()
    try:
        if args.resume is None:
            model=SAC("MultiInputPolicy",wrapped,**sc,device=rc["device"],seed=rc["seed"],
                    policy_kwargs={"features_extractor_class":SharedCameraEncoder,
                       "features_extractor_kwargs":{"features_dim":128},"net_arch":[128,128]},
                    verbose=1)
        else:
            model=SAC.load(args.resume,env=wrapped,device=rc["device"])
            replay=args.resume.parent/"replay.pkl"
            if replay.exists():
                model.load_replay_buffer(replay)
            # Segment boundaries restore the optimizer, policy and replay but
            # start a fresh simulator episode and intentionally use a new seed.
            # This is reproducible segmented training, not bitwise uninterrupted continuation.
            model.set_random_seed(rc["seed"])
        logger_formats=["stdout","csv"]+(["tensorboard"] if rc["tensorboard"] else [])
        model.set_logger(configure(str(out/"logs"),logger_formats))
        model.learn(total_timesteps=rc["steps"],callback=callback,reset_num_timesteps=args.resume is None,log_interval=1)
        model.save(out/"model.zip")
        if args.save_replay:model.save_replay_buffer(out/"replay.pkl")
        result={"status":"finished","steps":int(model.num_timesteps),"optimizer_updates":int(model._n_updates),
                "seconds":round(time.monotonic()-start,3),"model_sha256":sha256(out/"model.zip"),
                "checkpoint_file":"model.zip","device":str(model.device),"provenance":cfg["provenance"]}
        json_write(out/"result.json",result)
        print(result)
        return result
    finally:wrapped.close()
if __name__=="__main__":main()
