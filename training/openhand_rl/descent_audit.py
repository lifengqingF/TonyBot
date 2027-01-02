"""Reconstruct the offline fit and compare frozen M7 runs. Evaluator only."""
from pathlib import Path
import csv
import json
import sys
import numpy as np
from .depth_audit import summarize

ROOT = Path("artifacts/reduced18")


def read(p):
    return json.loads(p.read_text())["rows"][0]


def heights(r):
    return {t:points["little"][2]-40 for t,_,points in
            r["config"]["observed_markers"]["survey"] if "little" in points}


def fit():
    design,labels = [],[]
    for shape in ("glideH","riseA","riseB","riseC"):
        group = "glide" if shape=="glideH" else "pickup"
        files = sorted((ROOT/("steady-"+group)).glob(f"entry13-{shape}-20314100-*.json"))
        assert len(files)==2
        for p in files:
            r = read(p)
            z = heights(r)
            design.append([1,z[4880]-30,(z[4860]-z[4880])/20])
            labels.append([z[4920],1000*r["events"][0]["time_s"]-5000])
    coeff = np.linalg.lstsq(design,labels,rcond=None)[0]
    residual = labels-np.asarray(design)@coeff
    return coeff,np.sqrt(np.mean(residual**2,axis=0))


def audit(p):
    r = read(p)
    d = summarize(p)
    cfg = r["config"]
    cue = cfg["observed_markers"].get("descent")
    z = heights(r)
    d.update(m7=r["motors"]["little_flex"],line_N=r["drive"]["tension_N"],
             peak_depth_at=cfg["max_penetration_ms_digit_key"],
             first_span_ms=r["contacts"][0][0]*.5 if r["contacts"] else None,
             cue=cue,events=[(v["midi"],round(v["time_s"]*1e3,1)) for v in r["events"]],
             predicted_h40_error=None,late_model_ms=None)
    if cue:
        _,_,h,v,*_ = cue
        d.update(predicted_h40_error=23.723-.289*(h-30)-98.139*v-z[4920],
                 late_model_ms=-22.876+14.43*(h-30)+904.613*v)
    return d


if __name__=="__main__":
    print(fit())
    rows = [audit(p) for p in sorted(ROOT.glob("flow-*/*.json"))]
    with open(sys.argv[1],"x",newline="") as file:
        out = csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    print(len(rows),sum(d["passed"] for d in rows))
