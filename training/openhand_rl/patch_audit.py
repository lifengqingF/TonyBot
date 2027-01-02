"""Offline commissioning evidence only. No calibration is promoted."""
import csv
import json
from pathlib import Path
import sys


def audit(path):
    row = json.loads(path.read_text())["rows"][0]
    patch = row["config"]["patch"]
    samples = patch["rows"]
    good = [x for x in samples if x[4] and (patch["trip"] is None or x[1]<patch["trip"])]
    return dict(source=path.as_posix(),trip=patch["trip"],samples=len(samples),usable=len(good),
                visible=[sum(x[5][k] is not None for x in samples) for k in range(6)],
                max_m1=max(x[2] for x in samples),
                peak_mm=max((x[3] for x in good),default=None),
                last_mm=good[-1][3] if good else None,
                ons_offs=[(e["type"],e["midi"],round(1000*e["time_s"],2)) for e in row["events"]],
                spans=row["contacts"],faults=row["faults"],joint=row["limit"],
                pad=row["penetration_mm"],force=row["peak_N"],slack=row["drive"]["slack_steps"],
                clip=row["clipped"],tension=row["drive"]["tension_N"])


if __name__=="__main__":
    rows = [audit(p) for name in sys.argv[2:] for p in sorted(Path("artifacts/reduced18",name).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows))
