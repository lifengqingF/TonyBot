"""Independent pass and fault containment review of the 900 ms screen."""
import json
from pathlib import Path
from .tempo_audit import strict


def clean_abort(r):
    abort = r["abort"]
    if abort is None or r["passed"] or r["late_contacts"] or r["clipped"]:
        return False
    errors = set(r["faults"])
    if not errors.intersection({"age","stale"}) or errors-{
            "age","stale","unready","sequence","no_under","hold","timing"}:
        return False
    if any(e["type"]=="key_on" and e["time_s"]>abort+1e-8 for e in r["events"]):
        return False
    return not any(start*.0005>abort+1e-8 for start,_,_,_ in r["contacts"])


def review(path):
    summaries = []
    sources = None
    seeds = {}
    for folder in sorted(path.glob("*/*")):
        if not folder.is_dir():
            continue
        delay = folder.parent.name
        nominal = delay in ("20","40","jitter")
        trials = [json.loads(f.read_text()) for f in sorted(folder.glob("*.json"))]
        good = 0
        gaps = []
        failures = []
        for trial in trials:
            if sources is None:
                sources = trial["sources"]
            if trial["sources"]!=sources:
                raise ValueError("different builds")
            r = trial["rows"][0]
            c = r["config"]
            if (c["profile"]!="screen" or c["delay_ms"]!=delay or c["cap_A"]!=.675
                or r["beat_ms"]!=900 or c["branches"]!=44):
                raise ValueError("wrong configuration")
            signature = [c[k] for k in ("gap","offset","stiffness","down")]
            if seeds.setdefault(c["seed"],signature)!=signature:
                raise ValueError("fixture mismatch")
            if nominal:
                for t,spots in r["frames"]:
                    if any(not (35<=t-s[1]<=45 if delay=="jitter" else t-s[1]==int(delay)) for s in spots):
                        raise ValueError("wrong packet age")
            gaps.append(min([r["min_gap"][0]]+[c[k][0] for k in c if k.endswith("_mm_ms_geoms")]))
            if (strict(r) if nominal else clean_abort(r)) and r["drive"]["amps"]<=.675:
                good += 1
            else:
                failures.append((c["seed"],r["faults"]))
        summaries.append((delay,folder.name,good,len(trials),round(min(gaps),3),failures))
    return summaries


if __name__=="__main__":
    import sys
    for row in review(Path(sys.argv[1])):
        print(*row)
