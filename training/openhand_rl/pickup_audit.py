"""Offline only. No scoring or feedback changes."""
from .fan_audit import measure
from pathlib import Path
import csv
import json
import sys


def audit(path):
    row = measure(path)
    r = json.loads(path.read_text())["rows"][0]
    config = r["config"]
    study = config.get("release_study",{})
    spans = {}
    breaks = []
    for start,end,digit,key in r["contacts"]:
        pair = digit,key
        if pair in spans:
            breaks.append([digit, .5*(start-spans[pair]-1)])
        spans[pair] = end
    c3 = [x for x in r["contacts"] if x[2]=="little_pad" and x[3]=="piano_key_48_surface_0"]
    off = next((e["time_s"]*1000 for e in r["events"] if e["type"]=="key_off" and e["midi"]==48),None)
    row.update(breaks_ms=breaks,half_ms=sum(g==.5 for _,g in breaks),
               retry_ms=config["fan"].get("retry_ms"),study=study,
               pad_after_off_ms=round(c3[1][0]*.5-off,3) if len(c3)==2 and off is not None and study else None,
               performed=config["performed"])
    return row


if __name__=="__main__":
    paths = sorted(Path("artifacts/reduced18").glob("touch-*/left-score-*.json"))
    rows = [audit(p) for p in paths]
    with open(sys.argv[1],"x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),sum(x["strict"] for x in rows))
