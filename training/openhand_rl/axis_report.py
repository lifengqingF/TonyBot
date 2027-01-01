"""Summarize per-axis loads and retain exact clean-abort audit results."""
import csv
import json
from pathlib import Path
import sys
from .reduced_phase_report import outcomes


def write(file,rows):
    with file.open("x",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def collect(base):
    scores,axes = [],[]
    for path in sorted(base.glob("axis-*/*.json")):
        row = json.loads(path.read_text())["rows"][0]
        scenario = dict(batch=path.parent.name,case=path.stem,seed=row["config"]["seed"])
        phase,stats = outcomes(row)
        route = row["config"]["route"]
        at = row["abort"]
        scores.append(dict(**scenario,phase=phase,
                           **{k:stats.get(k,"") for k in ("strict","clean","identity_at_receipt","onset","contact")},
                           faults=" ".join(row["faults"]),count=len(row["events"])//2,
                           post_on_ms=" ".join(str(round(1000*e["time_s"],1)) for e in row["events"]
                                               if at is not None and e["type"]=="key_on" and e["time_s"]>at+1e-9),
                           gap_mm=row["min_gap"][0],limit_rad=row["limit"],
                           reaction_mNm=abs(route["m1_peaks"]["reaction_mNm"]["reaction_mNm"])))
        for i,(name,record) in enumerate(row["motors"].items(),1):
            axes.append(dict(**scenario,axis=i,name=name,**record))
    return scores,axes


if __name__=="__main__":
    base = Path(sys.argv[1])
    scores,axes = collect(base)
    write(base/"axis-scores.csv",scores)
    write(base/"axis-loads.csv",axes)
