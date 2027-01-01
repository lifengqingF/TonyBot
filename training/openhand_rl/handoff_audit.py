"""Offline CSV for the m10 to m11 bench. Does not grant a pass."""
from pathlib import Path
import csv
import json


def metric(path):
    row = json.loads(path.read_text())["rows"][0]
    config = row["config"]
    attacks = config["performed"]
    chords = [(x,y) for x,y in zip(attacks,attacks[1:])
              if row["task"][x["index"]]["on"]==row["task"][y["index"]]["on"]]
    errors = [abs(x[k]) for x in attacks for k in ("on_ms","off_ms")]
    return dict(trace=path.as_posix(),strict=row["sustained"],faults=row["faults"],
                events=len(row["events"]),pairs=len(attacks),spans=len(row["contacts"]),
                late=len(row["late_contacts"]),ready=len(row["ready"]),abort_s=row["abort"],
                max_ms=round(max(errors),3) if errors else None,
                hold_ms=[round(x["hold_ms"],2) for x in attacks],
                on_skew=[round(abs(x["on_ms"]-y["on_ms"]),3) for x,y in chords],
                off_skew=[round(abs(x["off_ms"]-y["off_ms"]),3) for x,y in chords],
                force_N=row["peak_N"],peak_A=max(x["peak_A"] for x in row["motors"].values()),
                gap_mm=row["min_gap"][0],
                case_mm=min(x[0] for x in config["installation"]["gaps_mm_ms"].values()),
                joint=row["limit"],worst_joint=config.get("worst_joint"),
                max_pad=config.get("max_penetration_ms_digit_key"),pad_peaks=config.get("pad_peaks"),
                first_slack=config.get("first_slack"),motion=config.get("transfer"),
                slack=row["drive"]["slack_steps"],clipped=row["clipped"],
                penetration_mm=row["penetration_mm"])


if __name__=="__main__":
    import sys
    paths = sorted(Path("artifacts/reduced18").glob("shift-*/*.json"))
    rows = [metric(path) for path in paths]
    with open(sys.argv[1],"x",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),sum(x["strict"] for x in rows))
