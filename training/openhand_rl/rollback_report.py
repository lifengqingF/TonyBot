"""Separate music, containment and partial mechanical outcomes."""
import json
from pathlib import Path
import sys
from .axis_report import write
from .reduced_phase_report import outcomes


def collect(base):
    rows = []
    for path in sorted(base.glob("back-*/*.json")):
        r = json.loads(path.read_text())["rows"][0]
        phase,metrics = outcomes(r)
        trace = r["config"]["thumb_energy"]
        t = r["abort"]
        stamp = 3240 if t is None else round(t*1000)
        snapshot = next((x for x in trace if x["ms"]==stamp),{})
        codes = ("strict","clean","identity_at_receipt","contact","onset")
        values = ("depth_mm","velocity_mm_s","line_mJ","excess_mJ","pad_mJ","rotor_mJ")
        rows.append(dict(batch=path.parent.name,case=path.stem,seed=r["config"]["seed"],
                         phase=phase,**{k:metrics.get(k,"") for k in codes},
                         faults=" ".join(r["faults"]),events=len(r["events"]),
                         contacts=len(r["contacts"]),late=len(r["late_contacts"]),
                         gap_mm=r["min_gap"][0],peak_N=r["peak_N"],at_ms=stamp,
                         **{k:snapshot.get(k,"") for k in values}))
    return rows


if __name__=="__main__":
    directory = Path(sys.argv[1])
    write(directory/"back-results.csv",collect(directory))
