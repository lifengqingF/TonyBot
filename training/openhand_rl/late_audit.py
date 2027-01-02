"""Separate arrival, threshold, registration and load-dependent observations."""
import csv
import json
from pathlib import Path
import sys
from .little_audit import measure


def sample(p):
    a = measure(p)
    c = json.loads(p.read_text())["rows"][0]["config"]
    threshold = next((e["interpolated"] for e in c["chain"]["physical"]
                      if e["edge"]=="press"),None)
    a.update(group=p.parent.name,load=p.name.split("coastA_")[1][:2],
             threshold=threshold,travel_ms=threshold-a["touch"] if threshold and a["touch"] else None)
    frames = c["observed_markers"]["survey"]
    for ms in (6720,6740,6760,6780,6800):
        s = next(((t,v["index"][2]) for stamp,t,v in frames
                  if stamp==ms and "index" in v),(None,None))
        tick = next((x for x in c["impact"] if x["ms"]==ms),{})
        a.update({f"{ms}_receipt":s[0],f"{ms}_height":s[1],
                  f"{ms}_current":tick.get("requested"),f"{ms}_depth":tick.get("depth_mm")})
    return a


if __name__=="__main__":
    with open(sys.argv[1],"x",newline="") as f:
        writer = None
        for group in sys.argv[2:]:
            for p in sorted(Path("artifacts/reduced18",group).glob("*.json")):
                a = sample(p)
                if writer is None:
                    writer = csv.DictWriter(f,list(a),lineterminator="\n")
                    writer.writeheader()
                writer.writerow(a)
