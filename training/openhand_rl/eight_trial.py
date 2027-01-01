"""Only nominal 800 ms feasibility, using the real physical camera and scoring."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .reduced18_install import FIXTURES,RIGS,run

if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("mode",choices=("cross","scale"))
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,required=True)
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=False,parents=True)
    jobs = [(args.directory/f"{i:02}-{args.mode}.json",args.seed+i,args.mode,800,42,.675,None,None,
             "screen",FIXTURES["reference"],"20",True,RIGS["nominal"],False,True) for i in range(args.count)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for result in pool.map(run,jobs):
            print(result,flush=True)
