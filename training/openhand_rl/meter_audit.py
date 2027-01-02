"""Evaluate packet-only load hypotheses against physical contacts after the run."""
from pathlib import Path
import csv
import json
import sys
from .load_detector import Observer


def audit(p):
    row = json.loads(p.read_text())["rows"][0]
    obs = Observer()
    for packet in row["config"]["pad_meter"]["rows"]:
        obs.receive(packet[1],packet)
    spans = [[a*.5,b*.5,key] for a,b,digit,key in row["contacts"] if digit=="index_pad"]
    touch = spans[0][0] if spans else None
    chain = row["config"]["chain"]
    on = next((round(e["time_s"]*1000,3) for e in chain["registered"] if e["type"]=="key_on"),None)
    result = dict(file=p.name,first_ms=touch,spans=spans,registered_ms=on,
                  peak_key_mm=chain["peak_mm"],trip=obs.tripped,
                  slack_steps=row["drive"]["slack_steps"],clip=row["clipped"],
                  peak_N=row["peak_N"],pad_mm=row["penetration_mm"],joint=row["limit"],
                  faults=row["faults"],strict=row["sustained"])
    for signal,ms in zip(("shaft","cushion"),obs.detected):
        result[signal+"_ms"] = ms
        result[signal+"_latency"] = ms-touch if ms and touch is not None else None
        result[signal+"_lead"] = 6800-ms if ms else None
        result[signal+"_on_span"] = any(a<=ms<=b and key.startswith("piano_key_74_")
                                        for a,b,key in spans) if ms else None
    return result


if __name__=="__main__":
    rows = [audit(p) for group in sys.argv[2:]
            for p in sorted(Path("artifacts/reduced18",group).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        table = csv.DictWriter(out,list(rows[0]),lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    print(len(rows))
