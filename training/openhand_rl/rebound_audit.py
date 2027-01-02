"""Offline physical evidence, never passed to policy."""
import csv
import json
import sys
from pathlib import Path
import numpy as np
from .datum_audit import metrics


def evaluate(path):
    payload = json.loads(path.read_text())
    out = metrics(path)
    record = payload["rows"][0]
    drop = payload["fixture"][-1]
    detection = drop[0] if drop else None
    cfg = record["config"]
    samples = np.asarray(cfg["rebound"])
    release = samples[samples[:,0]>=8480]
    trough = release[np.argmin(release[:,3])]
    active = release[(release[:,0]>=8600)&(release[:,0]<=8655)]
    after = [] if not drop else [span for span in record["contacts"] if span[1]*.5>=detection]
    onsets = [] if not drop else [e["midi"] for e in record["events"]
                                  if e["type"]=="key_on" and e["time_s"]*1000>=detection]
    wrong = [span for span in record["contacts"] if not
             ((span[2]=="little_pad" and span[3].startswith("piano_key_79_")) or
              (span[2]=="middle_pad" and span[3].startswith("piano_key_75_")))]
    out.update(worst=cfg.get("worst_joint"),wrong=wrong,
               min_bend_margin=trough[3],min_at_ms=trough[0],M7_applied_at_min=trough[2],
               peak_reversal_rad_s=max(active[:,4]),min_passive_Nm=min(active[:,5]),
               peak_constraint_Nm=max(active[:,6]),detection_ms=detection,
               no_touch_after=not after if drop else None,
               onset_after=onsets if drop else None,first_after=after[:1],
               M7_min_approach=min(samples[samples[:,0]<=5100,2]),
               abort_no_touch_no_onset=(not after and not onsets) if drop else None)
    return out


if __name__=="__main__":
    paths = sorted(p for p in Path("artifacts/reduced18").glob("rebound-*/*.json")
                   if p.parent.name!="rebound-stock")
    results = [evaluate(p) for p in paths]
    with open(sys.argv[1],"x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(results[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(len(results),sum(r["strict"] for r in results))
