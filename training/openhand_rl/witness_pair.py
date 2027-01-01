"""Replay historical high-side occlusions with the prior policy held fixed."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
from unittest.mock import patch
from .reduced18_margin import run
from .reduced18_nine_screen import FIXTURES,Screen
from .visibility_probe import BeforeTrim


def paired(job):
    cls = BeforeTrim if job[1]==20305103 else Screen
    with patch("openhand_rl.reduced18_nine_screen.Screen",cls):
        return run(job)


if __name__=="__main__":
    jobs = []
    for seed,mode in [(20305103,"scale"),(20305500,"cross")]:
        for dual in (False,True):
            for delay in ("20","40","jitter"):
                folder = Path(sys.argv[1])/str(seed)/("dual" if dual else "single")/delay/"stackHi"
                folder.mkdir(parents=True,exist_ok=False)
                jobs.append((folder/f"00-{mode}.json",seed,mode,900,42,.675,None,None,
                             "screen",FIXTURES["stackHi"],delay,dual))
    with ProcessPoolExecutor(max_workers=3) as pool:
        for job,result in zip(jobs,pool.map(paired,jobs)):
            print(job[0],result,flush=True)
