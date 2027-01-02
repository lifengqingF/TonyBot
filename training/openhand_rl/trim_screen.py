"""Mechanical factor isolation. No controller changes or probe commands in music."""
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .descent_screen import run


def jobs(out,group):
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
