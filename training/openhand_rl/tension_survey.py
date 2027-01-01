"""Offline two-branch adjuster survey. Never a controller input or a trim command."""
import csv
import json
import math
import sys
from pathlib import Path
from statistics import mean,stdev


FIELDS = ("run","cycle","turns","direction","pull_N","return_N")
PITCH_MM = .75


def survey(records):
    grouped = {}
    sessions = set()
    for row in records:
        if set(row)!=set(FIELDS) or not all(row.values()):
            raise ValueError("incomplete or unexpected columns")
        run = row["run"].strip()
        cycle = int(row["cycle"])
        direction = row["direction"]
        turns,pull,back = (float(row[k]) for k in FIELDS[2:3]+FIELDS[4:])
        if (not run or cycle<1 or direction not in ("up","down") or
                not all(map(math.isfinite,(turns,pull,back))) or min(pull,back)<0
                or abs(turns)*PITCH_MM>2.5):
            raise ValueError("invalid measurement")
        sessions.add(run)
        slot = grouped.setdefault((turns,direction),{})
        if cycle in slot:
            raise ValueError("duplicate cycle, turns and direction")
        slot[cycle] = (pull,back)
    turns = sorted({t for t,_ in grouped})
    if len(sessions)!=1 or len(turns)<3 or 0 not in turns:
        raise ValueError("one station run, zero and two other settings required")
    ids = set(grouped.get((0.,"up"),{}))
    if len(ids)<2 or any(set(grouped.get((t,d),{}))!=ids
                        for t in turns for d in ("up","down")):
        raise ValueError("repeat all settings in both directions at least twice")
    rows = []
    for t in turns:
        for d in ("up","down"):
            pair = grouped[t,d]
            common = [(a+b)/2 for a,b in pair.values()]
            rows.append(dict(turns=t,travel_mm=t*PITCH_MM,direction=d,
                             common_N=mean(common),repeat_sd_N=stdev(common),
                             imbalance_N=mean(a-b for a,b in pair.values()),
                             minimum_N=min(min(z) for z in pair.values())))
    x = [r["travel_mm"] for r in rows]
    center = mean(x)
    slope = sum((v-center)*r["common_N"] for v,r in zip(x,rows))/sum((v-center)**2 for v in x)
    return dict(run=sessions.pop(),cycles=len(ids),settings=rows,
                common_N_per_mm=slope,quarter_turn_N=slope*PITCH_MM/4,
                max_direction_difference_N=max(abs(a["common_N"]-b["common_N"])
                                                 for a,b in zip(rows[::2],rows[1::2])))


if __name__=="__main__":
    with Path(sys.argv[1]).open(encoding="utf-8-sig",newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=FIELDS:
            raise ValueError(FIELDS)
        print(json.dumps(survey(reader),allow_nan=False,indent=2))
