"""Offline index screening. All events, spans and forces are evaluator data."""
from pathlib import Path
import csv
import json
import sys


def assess(path):
    result = json.loads(path.read_text())
    row = result["rows"][0]
    name,seed,hardware,delay,_,_,segment = result["fixture"]
    assert segment=="index13"
    c = row["config"]
    obs = c["observed_markers"]
    samples = [(s,r,x["index"]) for s,r,x in obs["survey"] if "index" in x]
    def snapshot(t):
        return next(((s,r,*v) for s,r,v in samples if s==t),None)
    motions = [snapshot(t) for t in (6580,6620,6660,6700,6720,7400)]
    contact = row["contacts"]
    off_target = [v for v in contact if v[2]!="index_pad" or not v[3].startswith("piano_key_74_")]
    person = next((v for v in c.get("performed",[]) if v["key"]==74),{})
    commands = {k:row["motors"][k]["peak_A"] for k in ("index_flex","index_spread","wrist_pitch")}
    return dict(file=path.as_posix(),shape=name,seed=seed,hardware=hardware,delay=delay,
                strict=row["sustained"],faults=row["faults"],auth=c["permissions"],
                onset_ms=person.get("on_ms"),release_ms=person.get("off_ms"),hold_ms=person.get("hold_ms"),
                spans=len(contact),extra_spans=off_target,events=[(v["midi"],v["type"]) for v in row["events"]],
                xyz=motions,pickup=obs.get("index_pickup"),fall=obs.get("index_fall"),
                pad=row["penetration_mm"],max_at=c.get("max_penetration_ms_digit_key"),
                joint=row["limit"],peak_N=row["peak_N"],slack=row["drive"]["slack_steps"],
                first_slack=c.get("first_slack"),clipped=row["clipped"],line_N=row["drive"]["tension_N"],
                case_mm=min(a[0] for a in c["installation"]["gaps_mm_ms"].values()),gap_mm=row["min_gap"][0],
                M1_RMS=row["motors"]["index_flex"]["rms_A"],**commands)


if __name__=="__main__":
    paths = [p for directory in ("index-screen","index-cross","index-transfer")
             for p in sorted((Path("artifacts/reduced18")/directory).glob("*.json"))]
    rows = [assess(path) for path in paths]
    with open(sys.argv[1],"x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),sum(r["strict"] for r in rows))
