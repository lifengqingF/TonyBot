"""Estimate shaft motion on the sensor clock. Add physical labels only offline."""
import csv
import sys
from pathlib import Path
import json
import numpy as np
from .impact_audit import audit


def inspect(path):
    row = json.loads(path.read_text())["rows"][0]
    c = row["config"]
    stats = audit(path)
    start = next((v for v in c["permissions"] if v[1]==74),None)
    gap = {v["ms"]:v for v in c["impact"]}
    on = next((e["time_s"]*1000 for e in c["chain"]["registered"] if e["type"]=="key_on"),None)
    t = stats["touch"]
    ssi = np.array(c["pickup_ssi"])
    pitch = np.unwrap(ssi[:,3]*np.pi/8192)*4.4
    marker = c["observed_markers"]["survey"]
    g = next((e for e in c["performed"] if e["key"]==79),{})
    correction = [v for t,v in c.get("recoil_A",[])] or [0.]
    stats.update(g_on=g.get("on_ms"),g_hold=g.get("hold_ms"),g_release=g.get("off_ms"),
                 max_feedback=max(correction),min_feedback=min(correction),
                 first_slack=c.get("first_slack"),drag=c["fixture"]["drag_scale"],
                 reaction=abs(c["route"]["m1_peaks"]["reaction_mNm"]["reaction_mNm"]),
                 d_pairs=sum(e["type"]=="key_off" for e in c["chain"]["registered"]),
                 g_pairs=sum(e["type"]=="key_off" and e["midi"]==79 for e in row["events"]))
    reference = int(np.searchsorted(ssi[:,1],6600,side="right")-1)
    stats.update(permission_ms=start[2] if start else None,capture_ms=start[3] if start else None,
                 permission_gap_mm=gap[start[2]]["gap_mm"] if start and start[2] in gap else None,
                 prep_ms=t-start[2] if t and start else None,
                 touch_to_on_ms=on-t if t and on else None,registered_ms=on,
                 peak_depth=c["chain"]["peak_mm"],g_pad=c["pad_peaks"]["little"][0],
                 m1_peak=row["motors"]["index_flex"]["peak_A"],
                 return_min=c["route"]["limits"]["index_flex_return_in_N"][0])
    for ms in (6650,6690,6710,6740,6760,6780):
        j = int(np.searchsorted(ssi[:,1],ms,side="right")-1)
        frame = next(((s,f) for s,r,f in reversed(marker) if r<=ms and "index" in f),None)
        stats.update({f"{ms}_"+k:v for k,v in dict(
            payout=pitch[j]-pitch[reference],mm_s=(pitch[j]-pitch[j-5])*200,
            measured_A=ssi[j,4],age=ms-ssi[j,2]/1000,
            image_age=ms-frame[0] if frame else None,
            marker_z=frame[1]["index"][2] if frame else None,gap_mm=gap[ms]["gap_mm"]).items()})
    return stats


if __name__=="__main__":
    rows = [inspect(p) for folder in sys.argv[2:]
            for p in sorted(Path("artifacts/reduced18",folder).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        table = csv.DictWriter(out,list(rows[0]),lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    print(len(rows))
