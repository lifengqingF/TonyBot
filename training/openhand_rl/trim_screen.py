"""Mechanical factor isolation. No controller changes or probe commands in music."""
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .descent_screen import run


# Tolerance sensitivities on the original reel, no added beam or outlet.
LEVELS = {"stock":(0.,1.),"quarter":(.25,1.),"lower":(.125,1.),
          "upper":(.375,1.),"easy":(.25,.85),"drag":(.25,1.15),
          "corner":(.125,1.15),"back":(-.125,1.)}


def jobs(out,group):
    if group in ("trim","air"):
        air = group=="air"
        for name,(turns,drag) in LEVELS.items():
            for weight in ((46,50,54) if not air and name in ("stock","quarter") else (54,)):
                job = (out,f"soft48_{weight}",20316000,"reference","20",0,None,"impact")
                yield job,dict(meter="normal" if air else None,reversal="small" if air else False,
                               adjustment=(name,turns,drag))
        return
    if group=="factor":
        for seed,delay,key in [(20316000,"20",50),(20316001,"40",46)]:
            for weight in (46,50,54):
                for level in ("mass","compliance","base","pair"):
                    if level in ("base","pair") and weight!=key:
                        continue
                    job = (out,f"soft48_{weight}",seed,"reference",delay,0,None,"impact")
                    yield job,dict(fairlead=True if level=="base" else level,meter="normal",
                                   adjustment=(level,0.,1.))
        return
    raise ValueError(group)


def execute(spec):
    job,kwargs = spec
    return run(job,**kwargs)


if __name__=="__main__":
    out = Path(sys.argv[1])
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(execute,jobs(out,sys.argv[2])):
            print(result,flush=True)
