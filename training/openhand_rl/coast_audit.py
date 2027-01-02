"""Offline engineering screen in addition to the original music score."""
from pathlib import Path
import json
import sys
import csv
from .held_index_audit import inspect


def evaluate(path):
    a = inspect(path)
    row = json.loads(path.read_text())["rows"][0]
    c = row["config"]
    drive = c.get("governor",[])
    cuts = [v for v in drive if v[-1]>1.e-9]
    min_gap = min((v["gap_mm"] for v in c["impact"] if 6650<=v["ms"]<=6690),default=None)
    a.update(remaining_at_6690=min_gap,first_cut=cuts[0][0] if cuts else None,
             last_cut=cuts[-1][0] if cuts else None,cut_A=max((v[-1] for v in cuts),default=0.),
             peak_forward_mm_s=max((v[1] for v in drive),default=None),
             peak_reverse_mm_s=min((v[1] for v in drive),default=None),
             engineering_pass=a["strict"] and a["reaction"]<=40.5,
             reserve_mNm=40.5-a["reaction"],
             peak_reaction_ms=c["route"]["m1_peaks"]["reaction_mNm"]["t_ms"])
    return a


if __name__=="__main__":
    rows = [evaluate(p) for group in sys.argv[2:]
            for p in sorted(Path("artifacts/reduced18",group).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        w = csv.DictWriter(out,list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows))
