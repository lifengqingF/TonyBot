"""Collision geometry at start of step. Integrated depth at end. Offline only."""
import csv
import json
import sys
from pathlib import Path
from .coast_audit import evaluate


def measure(path):
    a = evaluate(path)
    r = json.loads(path.read_text())["rows"][0]
    c = r["config"]
    if path.parent.name=="g7-stock" and path.stem.endswith("-stock"):
        archived = path.parent.parent/"coast-new"/path.name.replace("-stock","")
        old = json.loads(archived.read_text())["rows"][0]
        assert all(old[k]==r[k] for k in old if k!="config")
    trace = c["g_trace"]
    spans = [x for x in r["contacts"] if x[2]=="little_pad"]
    t = spans[0][0]*.5 if spans else None
    j = next((i for i,v in enumerate(trace) if v[0]==t),None)
    peak = min(trace,key=lambda v:v[3])
    crossing = next((x[0]+.5 for x in trace if x[5]>=7.5),None)
    a.update(g_spans=len(spans),g_touch=t,
             closing_g=(trace[j-1][3]-trace[j][3])*2000 if j else None,
             surface_peak_ms=peak[0],slider_at_peak_end=peak[4],
             key_at_peak_end=peak[5],cross_step=crossing,
             touch_to_cross=crossing-t if t and crossing else None,
             g_speed=next((e["velocity_mm_s"] for e in r["events"]
                           if e["midi"]==79 and e["type"]=="key_on"),None),
             g_peak_A=r["motors"]["little_flex"]["peak_A"],
             g_local=(len(spans)==1 and spans[0][3]=="piano_key_79_surface_0" and
                      a["g_pairs"]==1 and a["g_pad"]<=1 and
                      abs(a["g_on"])<=20 and abs(a["g_release"])<=20 and
                      abs(a["g_hold"]-3600)<=20))
    return a


if __name__=="__main__":
    rows = [measure(p) for group in sys.argv[2:]
            for p in sorted(Path("artifacts/reduced18",group).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as f:
        writer = csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
