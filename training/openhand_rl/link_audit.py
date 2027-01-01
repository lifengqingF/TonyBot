"""Read-only comparison of physical reach, spring loads, stroke and gate failures."""
from pathlib import Path
import csv,json,sys
import numpy as np
from .depth_audit import summarize


def measure(path):
    result = summarize(path)
    row = json.loads(path.read_text())["rows"][0]
    cfg = row["config"]
    snaps = cfg.get("pitch_audit",[])
    path_y = [(t,x["middle"][1]) for t,_,x in cfg.get("observed_markers",{}).get("survey",[])
              if 800<=t<=4650 and "middle" in x]
    turn = [y for t,y in path_y if 1400<=t<=2050]
    rear = [y for t,y in path_y if 2600<=t<=3400]
    result["return_mm"] = max(rear)-min(turn) if turn and rear else None
    result["early_contacts"] = sum(1 for a,*_ in row["contacts"] if a*.5<row["task"][0]["on"]*1e3-190)
    result["max_motor_rad_s"] = row["drive"]["rad_s"]
    result["min_N"] = row["drive"]["min_N"]
    result["max_N"] = row["drive"]["tension_N"]
    result["temp_C"] = row["drive"]["temp_C"]
    for k in ("q","rotors","amps","spring_Nm"):
        result["max_sampled_"+k] = np.max(abs(np.array([s[k] for s in snaps])),axis=0).tolist() if snaps else []
    result["motor_margins"] = {k:row["motors"][k] for k in ("shoulder_pitch","elbow","wrist_pitch")}
    return result


if __name__=="__main__":
    rows = [measure(p) for p in sorted(Path("artifacts/reduced18").glob("link-*/*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        w = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows),sum(x["passed"] for x in rows))
