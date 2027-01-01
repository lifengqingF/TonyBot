"""Compare fixed and spatial M17 on identical frozen semantic trials."""
from concurrent.futures import ProcessPoolExecutor
import argparse
from pathlib import Path
from .semantic_route import Route,hardware
from .semantic_settle import PROFILES
from .semantic_stop import STOPS
from .reduced18_margin import run
from .reduced18_nine_screen import FIXTURES


def fixture(design,base):
    if design in ("easeLoose","easeTight"):
        from .semantic_reel import Reel
        return Reel(base,FIXTURES[base].yaw,index=True,trim=True,mm=4.4,
                    shape="ease",trim_turns=-.25 if design=="easeLoose" else .25)
    if design in STOPS or design in PROFILES or design in ("settle","ease","fill","blend"):
        from .semantic_reel import Reel
        return Reel(base,FIXTURES[base].yaw,index=True,trim=True,mm=4.4,shape=design)
    if design.startswith("rollback"):
        from .semantic_reel import Reel
        name,rate = design.split("_")
        if name not in ("rollback","rollback2","rollbackbase") or float(rate) not in (.9,1.,1.1):
            raise ValueError(design)
        return Reel(base,FIXTURES[base].yaw,index=True,trim=True,mm=4.4,
                    shape=name,thumb_rate=float(rate))
    if design.startswith("reel"):
        from .semantic_reel import Reel
        _,mm,rate,shape = design.split("_")
        if shape not in ("stock","smooth","ease40","ease60","ease80","trim15","trim25","trim35","stop25","align","spread","unload","lateral","stage","glide","soft11","soft7"):
            raise ValueError(shape)
        return Reel(base,FIXTURES[base].yaw,index=True,trim=True,mm=float(mm),
                    rate=float(rate),shape=shape)
    if design in ("fitted","fittedrough"):
        from .semantic_bowden import Housing
        return Housing(base,FIXTURES[base].yaw,trim=True,fitted=True,
                       drag_scale=2. if design.endswith("rough") else 1.)
    if design in ("liner","bowden","pair","rough","pairrough"):
        from .semantic_bowden import Housing
        return Housing(base,FIXTURES[base].yaw,design.startswith("pair"),
                       2. if design.endswith("rough") else 1.,design!="liner")
    if design in ("sheave","trim"):
        from .route_wrap import Sheave
        return Sheave(base,0.,FIXTURES[base].yaw,6.,design=="trim")
    if design=="ideal":
        return hardware(base,"balanced")
    return Route(base,float(design),FIXTURES[base].yaw)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("--seed",required=True,type=int)
    p.add_argument("--base",default="reference",choices=["reference","stackHi","stackLo"])
    p.add_argument("--paths",nargs="+",default=["ideal","0","10"])
    p.add_argument("--identity",choices=("thumb","index","middle","ring","little"))
    p.add_argument("--loss",nargs="+",type=int)
    p.add_argument("--workers",type=int,default=5)
    p.add_argument("--guard",action="store_true")
    p.add_argument("--delay",choices=["20","40","jitter"],default="20")
    p.add_argument("--rgb",action="store_true")
    p.add_argument("--caps",nargs=18,type=float,metavar="A")
    p.add_argument("--budget",choices=["rated","mixed","legacy"])
    from .reduced18_local_foc import PROFILES as INNER
    p.add_argument("--inner",nargs="+",choices=["ideal",*INNER],default=["ideal"])
    from .reduced18_group_trip import LINKS
    p.add_argument("--links",nargs="+",choices=LINKS)
    p.add_argument("--trip-motor",type=int,choices=(1,11))
    p.add_argument("--at",nargs="+",type=int)
    from .reduced18_thumb_return import CASES
    p.add_argument("--seat",nargs="+",choices=CASES)
    from .semantic_touch import WAVES
    p.add_argument("--wave",nargs="+",choices=WAVES)
    from .reduced18_group_trip import UNLOAD
    p.add_argument("--posture",nargs="+",choices=UNLOAD)
    p.add_argument("--rail",action="store_true")
    args = p.parse_args()
    if args.rail and not args.posture:
        p.error("--rail requires --posture")
    if args.posture and not args.wave:
        p.error("--posture requires --wave")
    if args.wave and (args.seat!=["stock"] or args.paths!=["stage2"]):
        p.error("--wave requires --seat stock --paths stage2")
    if args.seat and args.links!=["relief"]:
        p.error("--seat requires --links relief")
    if args.links or args.trip_motor or args.at:
        if not (args.links and args.trip_motor and args.at and args.inner==["ssi"] and not args.loss):
            p.error("use --links with --trip-motor --at --inner ssi and no camera drop")
    if any(x!="ideal" for x in args.inner) and not (args.budget or args.caps):
        p.error("inner driver requires --budget or --caps")
    if args.caps and args.budget:
        p.error("specify caps or budget")
    if args.budget:
        high = {"rated":set(),"mixed":{1,3,5,7,11,12,18},"legacy":set(range(1,19))}
        args.caps = [.675 if j in high[args.budget] else .5 for j in range(1,19)]
    jobs = []
    args.out.mkdir(exist_ok=False,parents=True)
    for design in args.paths:
        if (design in STOPS or design in PROFILES or design in ("settle","ease","fill","blend","easeLoose","easeTight") or design.startswith(("reel","rollback"))) and not args.guard:
            p.error("reel requires --guard")
        for t in args.loss or [None]:
            drop = (t,args.identity or ("thumb" if t<1000 or t>3000 else "index")) if t is not None else None
            for inner in args.inner:
                tag = "" if inner=="ideal" else "-"+inner
                jobs.append((args.out/f"{design}{tag}-{t}.json",args.seed,"scale",900,42,.675,None,
                         None,"screen",fixture(design,args.base),args.delay,True,None,True,True,
                         "rgb" if args.rgb else "direct",None,False,drop,"cable" if args.guard else "thumb14",True,args.caps, None if inner=="ideal" else inner))
    if args.links:
        jobs = [(args.out/f"{job[0].stem}-M{args.trip_motor}-{start}-{link}.json",
                 *job[1:],(link,args.trip_motor,start))
                for job in jobs for start in args.at for link in args.links]
    if args.seat:
        jobs = [(args.out/f"{job[0].stem}-{case}.json",*job[1:],case)
                for job in jobs for case in args.seat]
    if args.wave:
        jobs = [(args.out/f"{job[0].stem}-{wave}.json",*job[1:],wave)
                for job in jobs for wave in args.wave]
    if args.posture:
        jobs = [(args.out/f"{job[0].stem}-{item}.json",*job[1:],item)
                for job in jobs for item in args.posture]
    if args.rail:
        jobs = [(job[0],*job[1:],True) for job in jobs]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
