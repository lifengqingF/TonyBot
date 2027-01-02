"""Offline-only velocity, differential spring work and registration evidence."""
import csv
import json
from pathlib import Path
import sys


def audit(p):
    r = json.loads(p.read_text())["rows"][0]
    c = r["config"]
    spans = [x for x in r["contacts"] if x[2]=="index_pad"]
    stamp = spans[0][0]*.5 if spans else None
    before = next((x for x in c.get("impact",[]) if x["ms"]==stamp),{})
    note = next((x for x in c["performed"] if x["key"]==74),{})
    return dict(file=str(p),strict=r["sustained"],faults=r["faults"],touch=stamp,
                spans=len(spans),onset=note.get("on_ms"),release=note.get("off_ms"),hold=note.get("hold_ms"),
                speed=before.get("speed"),closing=before.get("closing_mm_s"),
                rotor=before.get("rotor_mJ"),diff=before.get("differential_mJ"),total=before.get("line_mJ"),
                current=before.get("effective"),pad=c["pad_peaks"].get("index",[None])[0],
                max_pad=r["penetration_mm"],peak_N=r["peak_N"],limit=r["limit"],gap=r["min_gap"][0],
                slack=r["drive"]["slack_steps"],clip=r["clipped"],tension=r["drive"]["tension_N"],
                peak_A=max(x["peak_A"] for x in r["motors"].values()),
                reserve=min(x["reserve_A"] for x in r["motors"].values()))


if __name__=="__main__":
    rows = [audit(p) for name in sys.argv[2:] for p in sorted(Path("artifacts/reduced18",name).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows))
