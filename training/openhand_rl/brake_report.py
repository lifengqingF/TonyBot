"""Compare last observed windows without assuming monotonic stopping."""
from collections import Counter
import json
from pathlib import Path
import sys


def intervals(rows,key):
    windows = []
    for row in rows:
        t = row["detect_ms"]
        if row[key]:
            if windows and windows[-1][1]==t-1:
                windows[-1][1] = t
            else:
                windows.append([t,t])
    return windows


def summary(data):
    rows = data["rows"]
    n = data["midi"]
    on = next(e for e in data["nominal_events"] if e["midi"]==n and e["type"]=="key_on")
    last = next((r for r in reversed(rows) if r["quiet"]),None)
    return dict(contact_ms=data["nominal_contact_ms"],on_ms=round(1000*on["time_s"],3),
                speed=round(on["velocity_mm_s"],2),quiet=intervals(rows,"quiet"),
                clean=intervals(rows,"clean"),faults=Counter(k for r in rows for k in r["faults"]),
                last_quiet={k:round(last[k],4) for k in
                    ("detect_ms","trusted_ms","changed_ms","depth_mm","speed_mm_s","peak_mm",
                     "travel_mm","cable_mJ","pad_mJ","rebound_mm_s")} if last else None)


if __name__=="__main__":
    for folder in sys.argv[1:]:
        for path in sorted(Path(folder).glob("*.json")):
            print(path.name,json.dumps(summary(json.loads(path.read_text()))))
