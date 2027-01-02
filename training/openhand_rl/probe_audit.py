"""Offline evidence for separate commissioning experiments."""
import csv
import json
from pathlib import Path
import sys


def observe(path):
    row = json.loads(path.read_text())["rows"][0]
    patch = row["config"]["patch"]
    trip = patch["trip"]
    usable = [q for q in patch["rows"] if q[4] and (trip is None or q[1]<trip)]
    spans = [[x*.5,y*.5,a,b] for x,y,a,b in row["contacts"]]
    events = [[e["midi"],e["type"],round(e["time_s"]*1000,2)] for e in row["events"]]
    current = patch["current"]
    installed = patch.get("audit",[])
    def sample(t):
        return next((v[1:] for v in current if v[0]==t),None)
    return dict(file=path.as_posix(),trip=trip,usable=len(usable),spans=spans,events=events,
                peak_reading=max((q[3] for q in usable),default=None),
                current_at_trip=sample(trip),current_10ms=sample(trip+10) if trip else None,
                first_negative=next((t for t,_,v in current if trip and t>=trip and v<0),None),
                occluded=sum(any(g!=("front_rail" if i%2 else "piano_key_74_surface_0") for g in ids)
                             for i,(_,ids) in enumerate(installed)),
                touch_after=sum(b>=trip for a,b,*_ in spans) if trip else None,
                new_after=sum(a>=trip for a,b,*_ in spans) if trip else None,
                on_after=sum(t>=trip and kind=="key_on" for _,kind,t in events) if trip else None,
                current_peak=max(abs(v) for _,_,v in current),peak_force=row["peak_N"],
                pad=row["penetration_mm"],joint=row["limit"],slack=row["drive"]["slack_steps"],
                clip=row["clipped"],faults=row["faults"])


if __name__=="__main__":
    rows = [observe(p) for group in sys.argv[2:] for p in sorted(Path("artifacts/reduced18",group).glob("*.json")) if "digit48" not in p.name]
    with open(sys.argv[1],"x",newline="") as f:
        table = csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    print(len(rows))
