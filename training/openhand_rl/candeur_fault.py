"""Inject a missed bank at exposure, never change the controller's observations after validation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch
from . import candeur_reference as vision
from .candeur_duet import run,RIGID


def failed(job):
    out,stamp,seed,shape,lift,segment = job
    directory = out/f"{segment}-{stamp}-{lift}"
    directory.mkdir(exist_ok=True)
    original = vision.RailCamera.capture

    def occlude(self,d,t):
        ts,centres = original(self,d,t)
        if ts==stamp:
            # Mask the left bank in all three views as if hidden by an opaque cover.
            centres = [None if j%8<4 else xy for j,xy in enumerate(centres)]
        return ts,centres

    dip,load,_ = RIGID[shape]
    # Matched driver demands until the latched halt. One worker per independent plant.
    with patch.object(vision.RailCamera,"capture",occlude), patch.dict(
            RIGID,{shape:(dip,load,lift*.001)}):
        return run((directory,segment,seed,"stackHi",shape,100))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--seed",type=int,default=20312711)
    parser.add_argument("--segment",choices=["phrase","complete"],default="phrase")
    parser.add_argument("--lift",nargs="+",type=int,choices=[0,60,85],default=[0,85])
    parser.add_argument("--phase",nargs="+",type=int,choices=[-130,-110,-90],default=[-130])
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    f5 = 15750 if args.segment=="phrase" else 130150
    jobs = [(args.out,f5+delta,args.seed,"return",lift,args.segment)
            for delta in args.phase for lift in args.lift]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for item in pool.map(failed,jobs):
            print(item,flush=True)
