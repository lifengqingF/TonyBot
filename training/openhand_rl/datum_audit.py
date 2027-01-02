"""Read-only calibration diagnostics. Group stress separately from normal trials."""
from pathlib import Path
import csv
import json
import sys

ROOT = Path("artifacts/reduced18")


def metrics(filename):
    payload = json.loads(filename.read_text())
    r = payload["rows"][0]
    shape,seed,base,age,z,drop = payload["fixture"]
    cfg = r["config"]
    survey = cfg.get("observed_markers",{})
    stamps = [(s,b,points["little"][2]-40) for s,b,points in survey.get("survey",[])
              if 4780<=s<=4880 and "little" in points]
    age_actual = next((b-s for s,b,h in stamps if s==4880),None)
    actions = cfg.get("performed",[])
    result = dict(file=filename.as_posix(),shape=shape,seed=seed,hardware=base,
                  kind=filename.name.split("-")[0],delay=age,observed_age=age_actual,bias=z,
                  strict=r["sustained"],faults=r["faults"],spans=len(r["contacts"]),
                  events=[(x["midi"],round(x["time_s"]*1e3,2)) for x in r["events"]],
                  end_force=cfg.get("end_total_N"),last_span=r["contacts"][-1:] or None,
                  cue=survey.get("descent"),early=stamps)
    for midi in (79,75):
        a = next((x for x in actions if x["key"]==midi),None)
        for key in ("on_ms","off_ms","hold_ms"):
            result[f"{midi}_{key}"] = round(a[key],3) if a else None
    m7 = r["motors"]["little_flex"]
    result.update(peak=m7["peak_A"],rms=m7["rms_A"],headroom=m7["reserve_A"],
                  peak_force=r["peak_N"],pad=r["penetration_mm"],joint=r["limit"],
                  tension=r["drive"]["tension_N"],slack=r["drive"]["slack_steps"],
                  clips=r["clipped"],case=min(x[0] for x in cfg["installation"]["gaps_mm_ms"].values()),
                  gap=r["min_gap"][0])
    return result


def summary(rows):
    for kind in sorted({r["kind"] for r in rows}):
        for shape in sorted({r["shape"] for r in rows}):
            group = [r for r in rows if r["kind"]==kind and r["shape"]==shape]
            if not group:
                continue
            print(kind,shape,sum(r["strict"] for r in group),len(group),
                  [round(max(r[k] for r in group),5) for k in
                   ("peak","rms","peak_force","pad","joint","tension","slack","clips","spans")])


if __name__=="__main__":
    rows = [metrics(f) for f in sorted(ROOT.glob("datum-*/*.json"))]
    with open(sys.argv[1],"x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary(rows)
