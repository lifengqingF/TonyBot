"""Diagnostics only. Never grants permission or overrides a failed trial."""
from pathlib import Path
import json
import csv
import sys
import numpy as np
from .link_audit import measure


def audit(path):
    row = measure(path)
    r = json.loads(path.read_text())["rows"][0]
    c = r["config"]
    samples = [x for x in c.get("pitch_audit",[]) if "span" in x]
    s = next((x for x in samples if x["ms"]==5750),None)
    row.update(contacts=sorted(set(tuple(v[2:]) for v in r["contacts"])),
               permissions=c["permissions"],last_image=c.get("observed_markers",{}).get("1",[None])[-1],
               digit_kinematics=None,spread_stroke_mm=None,peak_spool_rad=None)
    if s:
        J = np.array(s["span"]["J"]["middle"])
        error = -11.75-s["75"]["xyz_mm"][0]
        delta = float(error/J[0,3])
        row["digit_kinematics"] = dict(dx_mm=error,delta_rad=delta,
            extra_y_mm=float(delta*J[1,3]),extra_z_mm=float(delta*J[2,3]),m4_joint_payout_mm=7*delta,
            M4_extra_static_A=.04*delta/(.007*.06/.005),
            required_angle_rad=s["span"]["angles_rad"][3]+delta)
        row["spread_stroke_mm"] = (7*np.ptp([x["span"]["angles_rad"][3:5] for x in samples],axis=0)).tolist()
        row["peak_spool_rad"] = np.max(np.abs([x["span"]["spool_rad"] for x in samples]),axis=0).tolist()
    return row


if __name__=="__main__":
    rows = [audit(p) for p in sorted(Path("artifacts/reduced18").glob("span-*/*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        w = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows),sum(x["passed"] for x in rows))
