"""Flatten independent interlock audit, leaving all native records intact."""
from pathlib import Path
import json
import sys
from .axis_report import write
from .reduced18_group_trip import score


def collect(base):
    scores = []
    for path in sorted(base.glob("trip-*/*.json")):
        row = json.loads(path.read_text())["rows"][0]
        cfg = row["config"]
        g,a = cfg["inner"],cfg["interlock"]
        out = score(row)
        snap = a["snapshots"]
        result = dict(batch=path.parent.name,case=path.stem,seed=cfg["seed"],
                      link=a["link"],trip_us=g["trip_us"],notify_us=a["notify_us"],
                      apply_us=a["apply_us"],strict=out["strict"])
        for key in ("contained","after_trip","after_notify","after_apply","offs",
                    "new_spans","repeat_prior","physical"):
            v = out.get(key)
            result[key] = json.dumps(v) if isinstance(v,list) else v
        result.update(late=len(row["late_contacts"]),max_joint_excursion=row["limit"],
                      slack_steps=row["drive"]["slack_steps"],max_N=row["drive"]["tension_N"],
                      peak_pad_N=row["peak_N"],line_start_mJ=snap[0][1] if snap else None,
                      line_last_mJ=snap[-1][1] if snap else None,faults=" ".join(row["faults"]))
        for key in ("copper_J","failed_copper_J","shaft_J","peak_A"):
            result[key] = a[key] if snap else None
        scores.append(result)
    write(base/"trip-summary.csv",scores)


if __name__=="__main__":
    collect(Path(sys.argv[1]))
