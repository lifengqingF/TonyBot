from pathlib import Path
from .handoff_audit import metric
import csv,json,sys
def measure(p):
    row=metric(p)
    r=json.loads(p.read_text())["rows"][0]
    events=r["events"]
    c3=[(e["type"],round(e["time_s"]*1000-8550,3)) for e in events if e["midi"]==48]
    periods=[round(a[1]-b[1],3) for b,a in zip(c3,c3[1:]) if b[0]=="key_off" and a[0]=="key_on"]
    row.update(onsets=[(e["midi"],round(e["time_s"]*1000-1350,3)) for e in events if e["type"]=="key_on"],
               intended=len(r["task"]),c3_relative_ms=c3,c3_reset_ms=periods,
               contact_pairs=sorted(set(tuple(v[2:]) for v in r["contacts"])),
               survey=r["config"]["fan"]["estimates"],ready_history=r["config"]["permissions"])
    return row

if __name__=="__main__":
    rows=[measure(p) for p in sorted(Path("artifacts/reduced18").glob("fan-*/left-score-*.json"))]
    with open(sys.argv[1],"x",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),sum(x["strict"] for x in rows))
