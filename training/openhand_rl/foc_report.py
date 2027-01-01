"""Retain separate musical, camera-abort and local encoder outcomes."""
import json
from pathlib import Path
import sys
from .axis_report import write
from .reduced_phase_report import outcomes


def collect(base):
    scores,axes = [],[]
    for path in sorted(base.glob("foc-*/*.json")):
        row = json.loads(path.read_text())["rows"][0]
        cfg = row["config"]
        g = cfg.get("inner",{})
        tag = dict(batch=path.parent.name,case=path.stem,seed=cfg["seed"])
        for name,values in g.get("axes",{}).items():
            axes.append(dict(**tag,axis=name,**values))
        _,stats = outcomes(row)
        ons = [e for e in row["events"] if e["type"]=="key_on"]
        trip = g.get("trip_us")
        post = {}
        if trip is not None:
            t = trip/1000
            post = dict(touching=sum(a*.5<=t<b*.5 for a,b,*_ in row["contacts"]),
                        touches=sum(a*.5>t for a,*_ in row["contacts"]),
                        notes=" ".join(f"{e['midi']}@{1000*e['time_s']:.1f}" for e in ons
                                       if e["time_s"]*1000>t+1e-6))
        scores.append(dict(**tag,strict=int(row["sustained"]),ons=len(ons),
                           offs=len(row["events"])-len(ons),camera_abort_s=row["abort"],
                           camera_clean=stats.get("clean"),camera_new_note=stats.get("onset"),
                           rejected=g.get("rejected"),trip_us=trip,
                           touching_at_trip=post.get("touching"),later_contacts=post.get("touches"),
                           later_midi_at_ms=post.get("notes"),late=len(row["late_contacts"]),
                           peak_N=row["peak_N"],faults=" ".join(row["faults"])))
    write(base/"foc-summary.csv",scores)
    write(base/"foc-axes.csv",axes)


if __name__=="__main__":
    collect(Path(sys.argv[1]))
