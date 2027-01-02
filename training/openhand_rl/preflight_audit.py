"""Summarize simulation evidence outside the motor policy."""
import csv
import json
from pathlib import Path
import sys


def audit(path):
    data = json.loads(path.read_text())
    shape,seed,base,age,_,_,segment = data["fixture"]
    r = data["rows"][0]
    config = r["config"]
    vision = config["observed_markers"]
    def marker(stamp):
        return next((pts.get("index") for s,_,pts in vision["survey"] if s==stamp),None)
    d = next((a for a in config["performed"] if a["key"]==74),{})
    return dict(group=path.parent.name,shape=shape,seed=seed,base=base,age=age,segment=segment,
                passed=r["sustained"],faults=r["faults"],permission=config["permissions"],
                xyz6540=marker(6540),xyz6600=marker(6600),lead=vision.get("index_lead"),
                fall=vision.get("index_fall"),compression=config.get("max_penetration_ms_digit_key"),
                onset=d.get("on_ms"),off=d.get("off_ms"),hold=d.get("hold_ms"),
                events=[(e["midi"],e["type"],round(e["time_s"]*1000,2)) for e in r["events"]],
                spans=r["contacts"],gap=r["min_gap"][0],closest=r["min_gap"][1:],
                case=min(x[0] for x in config["installation"]["gaps_mm_ms"].values()),
                force=r["peak_N"],pad=r["penetration_mm"],joint=r["limit"],clip=r["clipped"],
                slack=r["drive"]["slack_steps"],first_slack=config.get("first_slack"),
                tension=r["drive"]["tension_N"],M1=r["motors"]["index_flex"]["peak_A"],
                M1rms=r["motors"]["index_flex"]["rms_A"],
                peak=max(x["peak_A"] for x in r["motors"].values()),
                reserve=min(x["reserve_A"] for x in r["motors"].values()))


if __name__=="__main__":
    root = Path("artifacts/reduced18")
    rows = [audit(path) for group in sys.argv[2:] for path in sorted((root/group).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows))
