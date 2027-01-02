"""Pair the 12 post-run reports with new from-start executions. Never count repeats."""
import csv
import json
from pathlib import Path
import sys
from .impact_audit import audit
from .key_chain_audit import report


def read(p):
    return json.loads(p.read_text())["rows"][0]


def compare(p,replay):
    a = read(p)
    config = a["config"]
    matches = None
    clearance = config["installation"]
    if "observed48" in p.name:
        b = read(replay/p.name)
        clearance = b["config"]["installation"]
        matches = (config.get("response_card",config["installation"])==b["config"]["response_card"]
                   and all(a[k]==b[k] for k in ("contacts","events","motors","drive","faults",
                                                 "sustained","penetration_mm","peak_N","limit","min_gap"))
                   and all(config[k]==b["config"][k] for k in ("chain","performed","impact","permissions")))
    notes = config["performed"]
    g = next((n for n in notes if n["key"]==79),{})
    row = audit(p)
    timeline = report(p)
    row.update(g_error=g.get("on_ms"),g_hold=g.get("hold_ms"),g_off=g.get("off_ms"),
               threshold=timeline["press_interpolated_ms"],registration=timeline["key_on_ms"],
               key_off=timeline["key_off_ms"],spans_ms=timeline["contact_spans_ms"],
               rail_wrist_mm=clearance["gaps_mm_ms"]["wrist_adapter/front_rail"][0],
               matches=matches,has_probe="patch" in config)
    return row


if __name__=="__main__":
    root = Path("artifacts/reduced18")
    rows = [compare(p,root/"split-replay") for p in sorted((root/"split-fresh").glob("*.json"))]
    if len(rows)!=36 or sum(r["matches"] is not None for r in rows)!=12:
        raise ValueError("incomplete cohort")
    with open(sys.argv[1],"x",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(sum(r["matches"] is True for r in rows),"matched replays")
    print(sum(r["has_probe"] for r in rows),"probes during play")
