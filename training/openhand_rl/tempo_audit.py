"""Independent check of completed raw trial logs, with no simulation imports."""
import argparse
import json
from pathlib import Path

MIDI = (60,62,64,65,67,69,71,72)
PADS = ("thumb","index","middle","thumb","index","middle","ring","little")


def strict(row):
    if not (row["mode"]=="scale" and row["passed"] and row["sustained"]
            and row["under"] and row["abort"] is None and not row["faults"]
            and not row["late_contacts"] and not row["clipped"] and row["peak_N"]<=4
            and row["limit"]<=.005 and row["penetration_mm"]<=1 and row["cushion_mm"]<=3.1
            and not row["drive"]["slack_steps"] and row["drive"]["rad"]<=5
            and row["drive"]["amps"]<=.75 and len(row["events"])==16 and len(row["contacts"])==8):
        return False
    for i,(key,pad) in enumerate(zip(MIDI,PADS)):
        on,off = row["events"][2*i:2*i+2]
        start,end,geom,surface = row["contacts"][i]
        if (on["midi"],off["midi"],on["type"],off["type"])!=(key,key,"key_on","key_off"):
            return False
        if geom!=pad+"_pad" or not surface.startswith(f"piano_key_{key}_"):
            return False
        target = 550+i*row["beat_ms"]
        a,b = on["time_s"]*1000,off["time_s"]*1000
        if max(abs(a-target),abs(b-target-160),abs(b-a-160))>20.000001:
            return False
        if start*.5>a+1e-6 or end*.5>b+1e-6:
            return False
    return True


def audit(directory):
    trials = [json.loads(f.read_text()) for f in sorted(directory.glob("*.json"))]
    if not trials:
        raise ValueError("empty directory")
    rows = [d["rows"][0] for d in trials]
    same = all(d["sources"]==trials[0]["sources"] and not d["fault"] and
               len(d["rows"])==1 for d in trials)
    unique = len({r["config"]["seed"] for r in rows})==len(rows)
    single = len({r["beat_ms"] for r in rows})==1
    strict_count = sum(map(strict,rows))
    headroom = {name:{key:min(r["motors"][name][key] for r in rows)
                      for key in ("reserve_A","reserve_Nm","reserve_V","reserve_rad")}
                for name in rows[0]["motors"]}
    return dict(beat=rows[0]["beat_ms"],count=len(rows),passed=sum(r["passed"] for r in rows),
                sustained=strict_count,stage_pass=bool(same and unique and single and
                strict_count==len(rows) and len(rows)>=8),peak_N=max(r["peak_N"] for r in rows),
                min_gap_mm=min(r["min_gap"][0] for r in rows),headroom=headroom)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    result = audit(args.directory)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["stage_pass"] else 1)
