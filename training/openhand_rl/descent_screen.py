"""Paired fixed assembly study. Output filenames identify the full fixture."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from .reduced18_margin import trial
from .route_screen import fixture
from .reduced18_train import digest


def conditions(group):
    if group in ("crossProbe","crossPlay"):
        for seed in (20315800,20315801):
            for delay in ("20","40"):
                yield seed,"reference",delay,0,None
        return
    if group in ("twoProbe","blindProbe","blindPlay"):
        yield (20315600 if group=="twoProbe" else 20315700),"reference","20",0,None
        return
    if group in ("optProbe","optPlay"):
        for delay in ("20","40"):
            yield 20315600,"reference",delay,0,None
        return
    if group=="impact":
        yield 20315500,"reference","20",0,None
        return
    if group in ("matchProbe","transferProbe"):
        yield (20315400 if group=="matchProbe" else 20315500),"reference","20",0,None
        return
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


def run(job,diagnostic=None,*,meter=None,fairlead=False,reversal=False,adjustment=None,little=None,carry=None):
    out,shape,seed,base,delay,z,drop,*segment = job
    # The fixture parameter never goes in the policy specification.
    card = None
    if isinstance(shape,tuple):
        shape,card = shape
    label = shape
    d5_g = None
    if shape.endswith(("_46","_50","_54")):
        shape,setting = shape.rsplit("_",1)
        d5_g = int(setting)
        if shape in ("digit48","coast48","soft48") and segment!=["impact"]:
            segment = ["hold13"]
    if card is not None:
        from .response_class import select_profile
        if shape!="observed48" or segment!=["impact"]:
            raise ValueError("unexpected card")
        shape = select_profile(card)
    spec = dict(policy="duet",start=1,segment=("hold13" if segment[0]=="impact" else segment[0]) if segment else "entry13",shape=shape,
                centered=True,setback_mm=7,pose="long")
    if shape in ("scanA","scanB","scanEarly","scanLoaded"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="scanB"),corridor=True,
                    occlude={"scanEarly":6700,"scanLoaded":7100}.get(shape)))
    if shape in ("shortA","shortB","shortPre","shortLoad"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="shortB"),corridor=True,head=True,
                    staged="short",occlude={"shortPre":6800,"shortLoad":7200}.get(shape)))
    if shape in ("stageA","stageB","stagePre","stageLoad"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="stageB"),corridor=True,head=True,
                    staged=True,occlude={"stagePre":6800,"stageLoad":7200}.get(shape)))
    if shape in ("headA","headB","headEarly","headNear","headLoaded"):
        spec.update(shape="softD",patch=dict(repeat=int(shape=="headB"),corridor=True,head=True,
                    occlude={"headEarly":6700,"headNear":6800,"headLoaded":7100}.get(shape)))
    for mount in ("patch","rear","pair","high","side"):
        if shape in (mount+"A",mount+"B",mount+"Loss"):
            spec.update(shape="softD",patch=dict(repeat=int(shape==mount+"B"),
                        occlude=6960 if shape==mount+"Loss" else None))
            if mount!="patch":
                spec["patch"]["rear"] = True if mount=="rear" else mount
            break
    if carry:
        spec["carry"] = "rise" if carry=="coupon" else carry
        if carry=="coupon":
            spec["backing_test"] = True
    if little:
        spec["little"] = little
    setup = fixture("stage2",base)
    if meter in ("loose","rough","partial"):
        from dataclasses import replace
        setup = replace(setup,drag_scale=1.5) if meter=="rough" else replace(setup,trim_turns=-3. if meter=="loose" else -.55)
    if adjustment is not None:
        from dataclasses import replace
        setup = replace(setup,trim_turns=adjustment[1],drag_scale=adjustment[2])
    row = trial(seed,"scale",900,42,.675,profile="screen",fixture=setup,meter=meter,fairlead=fairlead,reversal=reversal,
                delay=delay,dual=True,lead=True,spacing=True,semantic="direct",routing=True,
                axis_caps=[.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)],
                inner="ssi",rail=True,piece=spec,survey_z_mm=z,drop=drop,diagnostic=diagnostic,d5_g=d5_g,impact=bool(segment and segment[0]=="impact"))
    if diagnostic is not None and diagnostic.restoring:
        return row
    kind = "loss" if drop else "bias" if z else "jitter" if delay=="jitter" else "fixed"
    key = f"{kind}-{seed}-{base}-{delay}-{z}-{label}"
    if carry:
        key += "-"+carry
    if little:
        key += "-"+little
    if adjustment:
        key += "-"+adjustment[0]
    if meter:
        key += "-"+meter
    if drop and drop[0]!=4920:
        key += "-at"+str(drop[0])
    if card is not None:
        row["config"]["response_card"] = dict(card=card,profile=shape)
    with (out/(key+".json")).open("x") as f:
        json.dump(dict(rows=[row],fixture=job[1:],sources={p.name:digest(p)
                  for p in Path(__file__).parent.glob("*.py")}),f,allow_nan=False,separators=(",",":"))
    return key,row["sustained"],row["faults"]


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("group",choices=["crossProbe","crossPlay","twoProbe","blindProbe","blindPlay","optProbe","optPlay","impact","matchProbe","transferProbe","patch","frontdev","frontcheck","frontnew","pre","prehold","preval","preload","preexit","dtest","dcross","dfresh","cal","tune","new","return","check","abort"])
    parser.add_argument("shapes",nargs="+")
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    jobs = [(args.out,name,*case) for case in conditions(args.group) for name in args.shapes]
    if args.group in ("impact","optPlay","blindPlay","crossPlay"):
        jobs = [(*job,"impact") for job in jobs]
    elif args.group in ("prehold","preload","frontdev","frontcheck","frontnew"):
        jobs = [(*job,"hold13") for job in jobs]
    elif args.group.endswith("Probe") or args.group.startswith(("d","pre","patch")):
        jobs = [(*job,"index13") for job in jobs]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(run,jobs):
            print(result,flush=True)
