"""Offline summaries of physical events and observed approach errors."""
from pathlib import Path
from .handoff_audit import metric
import json
import csv
import sys


def record(path):
    values = metric(path)
    r = json.loads(path.read_text())["rows"][0]
    v = r["config"]["rail_vision"]
    estimates = list(v["estimates"].values())
    values.update(peak_error_estimate_mm=max((x["error"] for x in estimates),default=None),
                  measured_windows=len(estimates),expected_windows=len(v["deadlines"]),
                  pad_percent=r["config"]["piece"].get("pad_percent",100),
                  measured_holds_and_errors=r["config"]["performed"],
                  spans_below_50ms=[span for span in r["contacts"] if span[1]-span[0]<100])
    return values


if __name__=="__main__":
    pattern = sys.argv[2] if len(sys.argv)>2 else "eye-*/*.json"
    rows = [record(p) for p in sorted(Path("artifacts/reduced18").glob(pattern))]
    with open(sys.argv[1],"x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),sum(r["strict"] for r in rows))
