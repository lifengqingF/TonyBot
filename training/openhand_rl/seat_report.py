"""Evaluate M11 load at the last full interval before pad contact."""
from pathlib import Path
import json
import sys
from .axis_report import write
from .reduced18_group_trip import score


def approach(row,midi):
    first = next((a*.5 for a,b,pad,key in row["contacts"]
                  if pad=="thumb_pad" and key.startswith(f"piano_key_{midi}_")),None)
    t = row["config"]["thumb_return"]
    x = next((x for x in t["trace"] if first is not None and x[0]==first-.5),None)
    if x is None:
        return [first]+[None]*7
    return [first,x[4],x[5],*x[6:9],sum(x[6:9]),sum(x[6:9])-1000*t["preload_N"]**2/t["k"]]


def collect(base):
    records = []
    for file in sorted(base.glob("seat-*/*.json")):
        row = json.loads(file.read_text())["rows"][0]
        cfg = row["config"]
        t = cfg["thumb_return"]
        end = t["trace"][-1]
        audit = score(row)
        record = dict(batch=file.parent.name,case=file.stem,seed=cfg["seed"],seat=t["case"],
                      trip_us=cfg["inner"]["trip_us"],strict=audit["strict"],
                      contained=audit.get("contained"),ons=audit.get("after_trip"),
                      new_spans=audit.get("new_spans"),late=len(row["late_contacts"]),
                      contacts=len(row["contacts"]),faults=" ".join(row["faults"]),
                      min_N=t["min_N"],max_N=t["max_N"],slack_steps=row["drive"]["slack_steps"],
                      request_A=row["motors"]["thumb_abduction"]["request_A"],
                      peak_A=cfg["inner"]["axes"]["thumb_abduction"]["peak_current_A"],
                      min_rad=t["q_range"][0],max_rad=t["q_range"][1],
                      last_rad=end[1],last_pull_N=end[4],last_return_N=end[5],
                      last_spring_mNm=end[10],end_F4_N=t.get("end_F4_N"),end_F4_mm=t.get("end_F4_mm"))
        for midi in (60,65):
            names = ("contact_ms","pull_N","return_N","lines_mJ","joint_mJ",
                     "rotor_mJ","total_mJ","above_common_mJ")
            record.update({f"{midi}_{k}":v for k,v in zip(names,approach(row,midi))})
        records.append(record)
    write(base/"seat-summary.csv",records)


if __name__=="__main__":
    collect(Path(sys.argv[1]))
