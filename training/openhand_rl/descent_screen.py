"""Paired fixed assembly study. Output filenames identify the full fixture."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from .reduced18_margin import trial
from .route_screen import fixture
from .reduced18_train import digest


def conditions(group):
    if group=="patch":
        for seed in (20315300,20315400):
            yield seed,"reference","20",0,None
        return
    if group=="frontnew":
        for seed in (20315400,20315401):
            for base in ("reference","stackHi"):
                for age in ("20","40"):
                    yield seed,base,age,0,None
        return
    if group=="frontdev":
        yield 20315000,"stackHi","40",0,None
        return
    if group=="frontcheck":
        for seed in (20315300,20315301):
            for base,delay in (("reference","20"),("stackHi","40")):
                yield seed,base,delay,0,None
        return
    if group in ("pre","prehold","preval","preload","preexit"):
        seeds = [20315000] if group in ("pre","prehold") else [20315100,20315101]
        if group=="preexit":
            seeds = [20315200,20315201]
        for seed in seeds:
            for base in ("reference","stackHi"):
                for age in ("20","40"):
                    yield seed,base,age,0,None
        return
    if group in ("dtest","dcross","dfresh"):
        seeds = [20314900] if group=="dtest" else ([20314900,20314901] if group=="dcross" else [20315000,20315001])
        for seed in seeds:
            for base in ("reference","stackHi"):
                for age in ("20","40"):
                    yield seed,base,age,0,None
        return
    if group in ("return","check","abort"):
        for j in (range(4) if group=="check" else (2,3)):
            base = "reference" if j%2==0 else "stackHi"
            seed = (20314800 if group=="check" else 20314700)+j
            if group=="abort":
                for stamp in (4840,4880):
                    yield seed,base,"40",0,(stamp+40,"little")
            else:
                for delay in ("20","40"):
                    yield seed,base,delay,0,None
        return
    first = 20314700 if group=="new" else 20314600
    for j in range(4):
        base = "reference" if j%2==0 else "stackHi"
        for delay in ("20","40"):
            yield first+j,base,delay,0,None
            if group!="tune" and j==0:
                for offset in (-.35,.35):
                    yield first+j,base,delay,offset,None
        if group!="tune" and j in (0,1):
            yield first+j,base,"jitter",0,None
            yield first+j,base,"40",0,(4920,"little")


def run(job,diagnostic=None):
    out,shape,seed,base,delay,z,drop,*segment = job
    spec = dict(policy="duet",start=1,segment=segment[0] if segment else "entry13",shape=shape,
                centered=True,setback_mm=7,pose="long")
    if shape in ("highA","highB","highLoss"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="highB"),rear="high",
                    occlude=6960 if shape=="highLoss" else None))
    if shape in ("pairA","pairB","pairLoss"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="pairB"),rear="pair",
                    occlude=6960 if shape=="pairLoss" else None))
    if shape in ("rearA","rearB","rearLoss"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="rearB"),rear=True,
                    occlude=6960 if shape=="rearLoss" else None))
    if shape in ("patchA","patchB","patchLoss"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="patchB"),
                    occlude=6960 if shape=="patchLoss" else None))
    row = trial(seed,"scale",900,42,.675,profile="screen",fixture=fixture("stage2",base),
                delay=delay,dual=True,lead=True,spacing=True,semantic="direct",routing=True,
                axis_caps=[.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)],
                inner="ssi",rail=True,piece=spec,survey_z_mm=z,drop=drop,diagnostic=diagnostic)
    if diagnostic is not None and diagnostic.restoring:
        return row
    kind = "loss" if drop else "bias" if z else "jitter" if delay=="jitter" else "fixed"
    key = f"{kind}-{seed}-{base}-{delay}-{z}-{shape}"
    if drop and drop[0]!=4920:
        key += "-at"+str(drop[0])
    with (out/(key+".json")).open("x") as f:
        json.dump(dict(rows=[row],fixture=job[1:],sources={p.name:digest(p)
                  for p in Path(__file__).parent.glob("*.py")}),f,allow_nan=False,separators=(",",":"))
    return key,row["sustained"],row["faults"]


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("group",choices=["patch","frontdev","frontcheck","frontnew","pre","prehold","preval","preload","preexit","dtest","dcross","dfresh","cal","tune","new","return","check","abort"])
    parser.add_argument("shapes",nargs="+")
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    jobs = [(args.out,name,*case) for case in conditions(args.group) for name in args.shapes]
    if args.group in ("prehold","preload","frontdev","frontcheck","frontnew"):
        jobs = [(*job,"hold13") for job in jobs]
    elif args.group.startswith(("d","pre","patch")):
        jobs = [(*job,"index13") for job in jobs]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(run,jobs):
            print(result,flush=True)
