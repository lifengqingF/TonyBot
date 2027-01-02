"""Offline pairing harness. Keep fixture labels outside the control branch."""
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .descent_screen import conditions, run
from .response_class import select_profile
from .staged_signature import export


def jobs(root,out):
    entries = json.loads((root/"cross-cards"/"audit.json").read_text())
    for case in conditions("crossPlay"):
        seed,mechanics,delay,_,_ = case
        for suffix in ("_46","_50","_54"):
            filename = f"fixed-{seed}-{mechanics}-{delay}-0-shortA{suffix}.json"
            entry, = [e for e in entries if e["source"]==filename]
            record = export(root/"cross-probe"/filename)
            if record["sha256"]!=entry["sha256"] or record["veto"] or record["estimate"] is None:
                raise ValueError("ineligible commissioning evidence")
            card = json.loads((root/"cross-cards"/entry["card"]).read_text())
            select_profile(card)
            for label in ("sustain48"+suffix,"continuous48"+suffix,("observed48"+suffix,card)):
                yield out,label,*case,"impact"


if __name__=="__main__":
    out = Path(sys.argv[1])
    batch = list(jobs(Path("artifacts/reduced18"),out))
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(run,batch):
            print(result,flush=True)
