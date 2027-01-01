"""Offline matched event audit. Event list order at identical times may differ."""
import argparse
import json
from pathlib import Path


def paired(right,left):
    def keys(row,reflected):
        return sorted((124-e["midi"] if reflected else e["midi"],e["type"],e["time_s"])
                      for e in row["events"])
    a,b = keys(right,False),keys(left,True)
    if right["config"]["seed"]!=left["config"]["seed"] or not left["config"].get("mirror_drill"):
        raise ValueError("unpaired fixture")
    same = [e[:2] for e in a]==[e[:2] for e in b]
    times = [abs(x[2]-y[2])*1000 for x,y in zip(a,b)] if same else []
    return dict(seed=left["config"]["seed"],counts=[len(a),len(b)],key_match=same,
                worst_delta_ms=max(times,default=None),spans=[len(r["contacts"]) for r in (right,left)],
                strict=[r["sustained"] for r in (right,left)],
                faults=[r["faults"] for r in (right,left)])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    rows = {}
    for l,r in (("left","right"),("counter","fresh")):
        for child in sorted((args.root/("settle-"+l)).glob("left-drill-*.json")):
            other = args.root/("settle-"+r)/child.name.removeprefix("left-drill-")
            rows[child.name] = paired(*(json.loads(p.read_text())["rows"][0] for p in (other,child)))
    if len(rows)!=8:
        raise ValueError("expected eight fixture pairs")
    with args.output.open("x") as fp:
        json.dump(rows,fp,indent=2)
    for k,v in rows.items():
        print(k,v["strict"],v["key_match"],v["worst_delta_ms"],v["spans"])
