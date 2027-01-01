"""Reproducible reduced digit tuning. Separate frozen-policy evaluation."""
import argparse
import hashlib
import json
from pathlib import Path
from .reduced18_digit import trial
from .reduced18 import PROFILE


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def sources():
    return {p.name:digest(p) for p in [PROFILE]+[Path(__file__).with_name(f+".py")
            for f in ("piano","reduced18","reduced18_drive","reduced18_digit","reduced18_train")]}


def score(rows):
    def loss(r):
        if len(r["times_ms"]) != 2:
            return 5000
        on, off = r["times_ms"]
        return (1000*len(r["faults"]) + abs(on-300)+abs(off-460)
                + r["peak_N"] + .01*r["drive"]["slack_steps"])
    return sum(map(loss,rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage",choices=["tune","dev","test"])
    parser.add_argument("output",type=Path)
    parser.add_argument("--frozen",type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new output file")
    report = dict(stage=args.stage, sources=sources(), rows=[])
    rows = report["rows"]
    if args.stage == "tune":
        rows.append(trial(20290100,[1.1,.22,.42]))
        candidates = []
        for amplitude in (.55,.7,.8,.9,1.,1.1):
            pilot = [trial(seed,[amplitude,.2,.36]) for seed in range(20290101,20290104)]
            rows.extend(pilot)
            pairs = [r["times_ms"] for r in pilot if len(r["times_ms"]) == 2]
            if not pairs:
                continue
            on,off = [sum(x)/len(x) for x in zip(*pairs)]
            policy = [amplitude,round(.2+(.3-on/1000),4),round(.36+(.46-off/1000),4)]
            group = [trial(seed,policy) for seed in range(20290104,20290108)]
            rows.extend(group)
            candidates.append((score(group),policy))
        report["ranking"] = sorted(candidates)
        report["policy"] = min(candidates)[1] if candidates else None
    else:
        frozen = json.loads(args.frozen.read_text())
        if frozen["stage"] != "tune" or frozen["sources"] != report["sources"]:
            parser.error("expected matching frozen training report")
        report["tuning_sha256"] = digest(args.frozen)
        report["policy"] = frozen["policy"]
        seeds = range(20290200,20290208) if args.stage=="dev" else range(20290300,20290320)
        for seed in seeds:
            rows.append(trial(seed,report["policy"]))
    report["passed"] = sum(r["passed"] for r in rows)
    with args.output.open("x",encoding="utf8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
    print(report["policy"],report["passed"],"/",len(rows),report.get("ranking",""))


if __name__ == "__main__":
    main()
