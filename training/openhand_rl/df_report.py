"""Audit G4 inheritance, D4 physical continuity and F4 receipt-window observations."""
import json
from pathlib import Path
import sys
from .axis_report import write
from .reduced_phase_report import outcomes


def record(path):
    row = json.loads(path.read_text())["rows"][0]
    config = row["config"]
    phase,checks = outcomes(row)
    def span_count(midi):
        return sum(s[3].startswith(f"piano_key_{midi}_") for s in row["contacts"])
    def onset(midi):
        return next((round(e["time_s"]*1000,3) for e in row["events"]
                     if e["midi"]==midi and e["type"]=="key_on"),"")
    def window():
        for ms,spots in row["frames"]:
            dt = 3.25-ms*.001
            if .14<=dt<=.21:
                for label,stamp,u,_ in spots:
                    if label=="thumb":
                        yield abs(u+1.7),ms,stamp,u
    error,receipt,stamp,u = min(window(),default=("",)*4)
    approach = config["d4"]
    first = next((v for v in approach if v["gap_mm"]<=0),{})
    return dict(batch=path.parent.name,case=path.stem,seed=config["seed"],
                phase=phase,**{k:checks.get(k,"") for k in
                             ("strict","clean","identity_at_receipt","contact","onset")},
                passed=row["passed"],faults=" ".join(row["faults"]),events=len(row["events"]),
                d4_spans=span_count(62),d4_ms=onset(62),
                d4_closing_mm_s=first.get("closing_mm_s",""),
                d4_peak_gap_1450_1480_mm=max(v["gap_mm"] for v in approach if 1450<=v["ms"]<=1480),
                f4_ready=65 in row["ready"],f4_ms=onset(65),f4_spans=span_count(65),
                closest_abs_error_px=error,receipt_ms=receipt,capture_ms=stamp,thumb_u_px=u,
                lag=config["thumb_lag"],g4_spans=span_count(67),gap_mm=row["min_gap"][0],
                peak_N=row["peak_N"],clipped=row["clipped"],slack=row["drive"]["slack_steps"],
                reaction_mNm=abs(config["route"]["m1_peaks"]["reaction_mNm"]["reaction_mNm"]))


if __name__=="__main__":
    base = Path(sys.argv[1])
    write(base/"df-results.csv",[record(f) for f in sorted(base.glob("df-*/*.json"))])
