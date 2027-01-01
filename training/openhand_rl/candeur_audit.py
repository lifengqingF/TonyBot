"""Read-only diagnostics for the detached m1-4 experiment. Never grants a pass."""
import json
from pathlib import Path


def audit(row):
    pairs, clean, holds, errors, irregular = [], [], [], [], []
    for i, cue in enumerate(row["task"], 1):
        on = cue["on"]
        key = cue["midi"]
        hits = [h for h in row["contacts"] if -.19 < .0005*h[0]-on < .25]
        if (len(hits)==1 and hits[0][2]==cue["name"]+"_pad"
                and hits[0][3].startswith(f"piano_key_{key}_")):
            clean.append(i)
        events = [e for e in row["events"] if -.3 < e["time_s"]-on < .45]
        if [(e["type"], e["midi"]) for e in events] == [("key_on", key), ("key_off", key)]:
            pairs.append(i)
            a, b = [e["time_s"] for e in events]
            holds.append(round((b-a)*1000, 4))
            errors.append(round(max(abs(a-on), abs(b-on-.16))*1000, 4))
            if errors[-1] > 20 or abs(holds[-1]-160) > 20:
                irregular.append(i)
    task = set(range(1, len(row["task"])+1))
    return dict(strict=row["sustained"], faults=row["faults"],
                events=len(row["events"]), pairs=len(pairs), missing=sorted(task-set(pairs)),
                spans=len(row["contacts"]), unique=len(clean), other=sorted(task-set(clean)),
                irregular=irregular, worst_ms=max(errors,default=None),
                hold_ms=[min(holds),max(holds)] if holds else [],
                gap_mm=row["min_gap"][0], force_N=row["peak_N"],
                peak_A=max(m["peak_A"] for m in row["motors"].values()),
                slack=row["drive"]["slack_steps"], clipped=row["clipped"])


if __name__ == "__main__":
    import sys
    for root in sys.argv[1:]:
        for path in sorted(Path(root).glob("*.json")):
            print(path, json.dumps(audit(json.loads(path.read_text())["rows"][0])))
