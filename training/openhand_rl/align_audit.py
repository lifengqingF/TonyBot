"""Read-only summary of failed or successful alignment and voice trials."""
import csv,json,sys
from pathlib import Path
from .handoff_audit import metric


def summary(path):
    r = json.loads(path.read_text())["rows"][0]
    config = r["config"]
    row = metric(path)
    study = config.get("release_study",{})
    load = config.get("normal_C3_N",[])
    off = next((e["time_s"]*1000 for e in r["events"] if e["midi"]==48 and e["type"]=="key_off"),None)
    follow = [start*.5 for start,_,pad,key in r["contacts"] if pad=="little_pad" and
              key.startswith("piano_key_48_") and off is not None and start*.5>off]
    peak = max((n for t,n in load if follow and t>=follow[0]),default=None)
    probes = []
    for rig in config.get("resolution",[]):
        gaps = [dist for gaps in rig["gaps"] for _,dist in gaps]
        probes.append([rig["dt_ms"],[len(sp) for sp in rig["spans"]],max(gaps,default=None)])
    row.update(played=r["events"],performed=config["performed"],study=study,substeps=probes,
               next_span_ms=round(follow[0]-off,3) if follow else None,
               second_peak_to_8950_N=peak,permissions=config["permissions"],
               contact_pairs=sorted(set(tuple(x[2:]) for x in r["contacts"])))
    return row


if __name__=="__main__":
    rows = [summary(p) for p in sorted(Path("artifacts/reduced18").glob("align-*/*.json"))]
    with open(sys.argv[1],"x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),sum(x["strict"] for x in rows),sum(x["pairs"] for x in rows))
