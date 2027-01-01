"""Run independent MuJoCo/OpenGL workers. Unique reports preserve failed runs."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import subprocess
import sys
from pathlib import Path


def worker(cmd):
    subprocess.run(cmd,check=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--workers",type=int,default=2)
    parser.add_argument("--seed",type=int,default=20292600)
    parser.add_argument("--count",type=int,default=8)
    parser.add_argument("--params",type=float,nargs=3,default=[.55,.132,.06])
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    jobs = []
    for j,mode in enumerate(["home","middle","thumb","index"]+
                             ["mixed","order","overlap"]+["cross"]*args.count):
        fault = mode in ("mixed","order","overlap")
        path = args.out/f"{j:02}-{mode}.json"
        cmd = [sys.executable,"-m","openhand_rl.reduced18_cross",str(path),
               "cross" if fault else mode,"--seed",str(args.seed+j),
               "--params",*map(str,args.params)]
        if fault:
            cmd.extend(["--fault",mode])
        jobs.append(cmd)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(worker,jobs))
