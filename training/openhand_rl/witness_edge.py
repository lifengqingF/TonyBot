"""Mounting-edge probes, selected solely on initial fixture dimensions."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import numpy as np
from .reduced18_margin import run
from .reduced18_nine_screen import FIXTURES


if __name__=="__main__":
    jobs = []
    seeds = [i for i in range(20306300,20306500)
             if (np.random.default_rng(i).uniform([-1,4],[1,5])>[.8,4.8]).all()][:4]
    for seed in seeds:
        for dual in (False,True):
            folder = Path(sys.argv[1])/("dual" if dual else "single")/"40"/"stackHi"
            folder.mkdir(parents=True,exist_ok=True)
            jobs.append((folder/f"{seed}-scale.json",seed,"scale",900,42,.675,None,None,
                         "screen",FIXTURES["stackHi"],"40",dual))
    with ProcessPoolExecutor(max_workers=4) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)
