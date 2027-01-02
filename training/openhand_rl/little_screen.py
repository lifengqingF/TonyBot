"""Full held pair, original D5 coastA. Only M7 differs."""
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .descent_screen import run


def jobs(out,group,profiles):
    first,weights = {"match":(20316400,[50]),"fresh":(20316500,[50]),
                     "loads":(20316500,[46,54])}[group]
    for profile in profiles:
        for seed in (first,first+1):
            for age in ("20","40"):
                for weight in weights:
                    yield (out,"coastA_"+str(weight),seed,"reference",age,0,None,"impact"),profile


def execute(pair):
    return run(pair[0],little=pair[1])


if __name__=="__main__":
    folder = Path(sys.argv[1])
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for answer in pool.map(execute,jobs(folder,sys.argv[2],sys.argv[3:])):
            print(answer,flush=True)
