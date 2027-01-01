"""Evaluator-only note diagnostics for fixed-clock full-scale runs."""
from pathlib import Path
import json
import sys
from .axis_report import write


def assess(r):
    notes = []
    events = r["events"]
    for i,cue in enumerate(r["task"]):
        n = cue["midi"]
        matched = [e for e in events if e["midi"]==n]
        onset = [e["time_s"]*1000 for e in matched if e["type"]=="key_on"]
        off = [e["time_s"]*1000 for e in matched if e["type"]=="key_off"]
        target = 550+900*i
        a,b = (onset or [None])[0],(off or [None])[0]
        spans = [c for c in r["contacts"] if c[2]==cue["name"]+"_pad"
                 and c[3].startswith(f"piano_key_{n}_")]
        issues = []
        if n not in r["ready"]:
            issues.append("unready")
        if len(onset)!=1 or len(off)!=1:
            issues.append("sequence")
        if len(spans)!=1:
            issues.append("contact_count")
        if a is not None and abs(a-target)>20.00001:
            issues.append("on")
        if b is not None and abs(b-target-160)>20.00001:
            issues.append("off")
        hold = b-a if a is not None and b is not None else None
        if hold is not None and abs(hold-160)>20.00001:
            issues.append("hold")
        notes.append(dict(midi=n,spans=len(spans),ons=len(onset),offs=len(off),
                          on_error=None if a is None else round(a-target,4),
                          off_error=None if b is None else round(b-target-160,4),
                          hold_ms=None if hold is None else round(hold,4),issues=" ".join(issues)))
    return notes


def collect(base):
    rows,notes = [],[]
    for path in sorted(base.glob("clock-*/*.json")):
        r = json.loads(path.read_text())["rows"][0]
        g = r["config"]
        tag = dict(batch=path.parent.name,seed=g["seed"],wave=g["wave"])
        result = assess(r)
        notes.extend(dict(**tag,**x) for x in result)
        rows.append(dict(**tag,strict=int(r["sustained"]),faults=" ".join(r["faults"]),
                         note_failures=" | ".join(str(x["midi"])+" "+x["issues"] for x in result if x["issues"]),
                         worst_ms=max((abs(x[k]) for x in result for k in ("on_error","off_error")
                                       if x[k] is not None),default=None),
                         peak_N=r["peak_N"],slack_steps=r["drive"]["slack_steps"],
                         max_line_N=r["drive"]["tension_N"],min_line_N=r["drive"]["min_N"],
                         peak_A=max(v["request_A"] for v in r["motors"].values()),
                         sight=g.get("cadence",{}).get("sight")))
    write(base/"clock-summary.csv",rows)
    write(base/"clock-notes.csv",notes)


if __name__=="__main__":
    collect(Path(sys.argv[1]))
