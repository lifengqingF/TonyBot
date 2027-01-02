"""Offline pairing harness. Keep fixture labels outside the control branch."""
import json
import argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .descent_screen import conditions, run
from .response_class import select_profile, classify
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
            observed = json.loads((root/"cross-probe"/filename).read_text())["rows"][0]["config"]["patch"]
            if classify(observed)!=card:
                raise ValueError("card differs from measured response")
            select_profile(card)
            for label in ("sustain48"+suffix,"continuous48"+suffix,("observed48"+suffix,card)):
                yield out,label,*case,"impact"


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--cards-only",action="store_true")
    args = parser.parse_args()
    out = args.out
    batch = list(jobs(Path("artifacts/reduced18"),out))
    if args.cards_only:
        batch = [job for job in batch if isinstance(job[1],tuple)]
    out.mkdir()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for result in pool.map(run,batch):
            print(result,flush=True)
