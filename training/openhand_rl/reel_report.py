"""Aggregate reel results without redefining the existing abort or music gates."""
import csv
import json
from pathlib import Path
import sys
from .reduced_phase_report import outcomes


def records(base):
    for path in sorted(base.glob("reel-*/*.json")):
        row = json.loads(path.read_text())["rows"][0]
        route = row["config"]["route"]
        peaks = route["m1_peaks"]
        phase,metrics = outcomes(row)
        yield dict(trial=path.parent.name,case=path.stem,seed=row["config"]["seed"],
                   phase=phase,**{k:metrics.get(k,"") for k in
                                 ("strict","clean","identity_at_receipt","onset","contact")},
                   faults=" ".join(row["faults"]),min_gap_mm=row["min_gap"][0],
                   exposure_ms=route["above_40_5_ms"],
                   **{k:round(abs(v[k]),6) for k,v in peaks.items()})


if __name__=="__main__":
    base = Path(sys.argv[1])
    rows = list(records(base))
    with (base/"reel-results.csv").open("x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
