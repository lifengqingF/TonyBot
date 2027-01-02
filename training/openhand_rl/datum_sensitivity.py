"""Offline local sensitivity of the M7 pickup only, never a plant trial."""
from copy import deepcopy
from pathlib import Path
import csv
import json
import sys
import numpy as np
from .candeur_descent import estimate, robust, pickup


def perturb(history, stamp, delta):
    copy = deepcopy(history)
    for s,_,d in copy:
        if stamp in ("all",s):
            d["little"][2] += delta
    return copy


def action(shape, cue):
    # Common inactive and relief terms cancel in this instantaneous comparison.
    return np.array([.59*load+trim for load,trim in
                     (pickup(shape,cue,ms*.001,ms*.001-3.6) for ms in range(-120,61))])


def assess(path):
    payload = json.loads(path.read_text())
    shape,seed,base,delay,*_ = payload["fixture"]
    cfg = payload["rows"][0]["config"]["observed_markers"]
    history = [item for item in cfg["survey"] if 4780<=item[0]<=4880]
    estimator = estimate if shape=="phaseG" else robust
    ref = estimator(history,5000)
    assert ref is not None and np.allclose(ref,cfg["descent"])
    initial = action(shape,ref)
    for stamp in ("all",4860,4880):
        for offset in (-.35,.35):
            new = estimator(perturb(history,stamp,offset),5000)
            change = np.max(abs(action(shape,new)-initial))
            yield dict(seed=seed,base=base,delay=delay,shape=shape,stamp=stamp,
                       offset_mm=offset,no_cue=new is None,
                       dv_mm_s=None if new is None else (new[3]-ref[3])*1000,
                       max_request_change_mA=change*1000)


if __name__=="__main__":
    rows = [v for f in sorted(Path("artifacts/reduced18/datum-new").glob("fixed-*.json"))
            for v in assess(f)]
    with open(sys.argv[1],"x",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for shape in ("phaseG","pairedG"):
        for stamp in ("all",4860,4880):
            a = [r for r in rows if r["shape"]==shape and r["stamp"]==stamp]
            print(shape,stamp,max(r["max_request_change_mA"] for r in a),sum(r["no_cue"] for r in a))
