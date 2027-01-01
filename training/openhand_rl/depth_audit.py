"""Read-only reach summaries. Preserve every native score and fault."""
import csv,json,sys
from pathlib import Path
import numpy as np


def summarize(p):
    r = json.loads(p.read_text())["rows"][0]
    cfg = r["config"]
    observations = cfg.get("observed_markers",{})
    path = [v["middle"] for t,_,v in observations.get("survey",[])
            if 800<=t<=4300 and "middle" in v]
    limits = np.array(path).T if path else []
    case = cfg.get("installation",{}).get("gaps_mm_ms",{})
    actions = cfg.get("performed",[])
    errs = [abs(a[key]) for a in actions for key in ("on_ms","off_ms")]
    return dict(path=p.as_posix(),passed=r["sustained"],faults=r["faults"],
                events=len(r["events"]),spans=len(r["contacts"]),peak_N=r["peak_N"],
                A=r["drive"]["amps"],clipped=r["clipped"],slack=r["drive"]["slack_steps"],
                joint_rad=r["limit"],pad_mm=r["penetration_mm"],
                case_mm=min((v[0] for v in case.values()),default=None),
                gap_mm=r["min_gap"][0],pose=cfg.get("pose_fit"),
                marker_last=observations.get("0",[None])[-1],
                sweep_mm=[(min(a),max(a)) for a in limits],
                max_error_ms=max(errs,default=None),performed=actions)


if __name__=="__main__":
    rows = [summarize(p) for p in sorted(Path("artifacts/reduced18").glob("depth-*/*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        w = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows),sum(x["passed"] for x in rows))
