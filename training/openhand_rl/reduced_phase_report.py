"""Summarize actual contact onsets, key-ons and aborts by receipt phase."""
import argparse
import json
from collections import Counter
from pathlib import Path

from .semantic_phase import audit


def outcomes(row):
    drop = row["config"]["drop"]
    if not drop:
        return "score", {"strict":int(row["sustained"])}
    stamp = drop[0]
    beat = row["beat_ms"]
    phase = (stamp-550+beat//2)%beat-beat//2
    matched = (row["abort"] is not None and abs(row["abort"]-stamp*.001)<1e-9
               and "identity" in row["faults"])
    return phase,dict(identity_at_receipt=int(matched),
                      clean=int(matched and audit(row)),
                      onset=int(any(e["type"]=="key_on" and e["time_s"]>stamp*.001+1e-9
                                    for e in row["events"])),
                      contact=int(any(c[0]*.5>stamp for c in row["contacts"])),
                      collision=int("collision" in row["faults"]),
                      late=int(bool(row["late_contacts"])))


def summarize(directory):
    counts = {}
    for path in sorted(directory.glob("*.json")):
        row = json.loads(path.read_text())["rows"][0]
        phase,result = outcomes(row)
        counts.setdefault(str(phase),Counter()).update(total=1,**result)
    return counts


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directories",nargs="+",type=Path)
    for directory in p.parse_args().directories:
        print(directory,json.dumps(summarize(directory)))
