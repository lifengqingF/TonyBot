"""Separate active contacts, held keys, new contacts and post-latch key events."""
from pathlib import Path
import sys
import json
from .axis_report import write
from .reduced_phase_report import outcomes


def record(path):
    row = json.loads(path.read_text())["rows"][0]
    phase,stats = outcomes(row)
    config = row["config"]
    drop = config.get("drop")
    t = drop[0] if drop else -1
    samples = config.get("stop_window",[])
    at = next((s for s in samples if s["ms"]==t),{})
    before = [s for s in samples if s["ms"]<t]
    after = [s for s in samples if s["ms"]>=t]
    def active(time):
        return [x[2]+"/"+x[3] for x in row["contacts"] if x[0]*.5<=time<=x[1]*.5]
    previous = [e for e in row["events"] if e["time_s"]*1000<=t+1e-6]
    held = sorted(e["midi"] for e in previous if e["type"]=="key_on"
                  and not any(z["type"]=="key_off" and z["midi"]==e["midi"]
                              and z["time_s"]>e["time_s"] for z in previous))
    def events(kind):
        return " ".join(f'{e["midi"]}@{1000*e["time_s"]:.1f}' for e in row["events"]
                        if e["type"]==kind and 1000*e["time_s"]>t+1e-6)
    def stamps(frames):
        return [(ms,spots[0][1]) for ms,spots in frames if ms<t and len(spots)==5]
    last = stamps(row["frames"])
    labels = ("line_mJ","differential_mJ","rotor_mJ","pad_mJ","force_N","depth_mm","key_velocity_mm_s")
    return dict(batch=path.parent.name,trial=path.stem,seed=config["seed"],phase=phase,
                **{k:stats.get(k,"") for k in ("strict","identity_at_receipt","clean","onset","contact","collision","late")},
                received_ms=t if drop else "",last_full_capture_ms=last[-1][1] if last else "",
                last_full_receipt_ms=last[-1][0] if last else "",
                faults=" ".join(row["faults"]),held_at_receipt=" ".join(map(str,held)),
                contact_pre=" ".join(active(t-.5)),contact_step=" ".join(active(t)),
                subsequent_on=events("key_on"),subsequent_off=events("key_off"),
                later_contacts=" ".join(f"{a}/{b}@{s*.5}-{e*.5}" for s,e,a,b in row["contacts"] if s*.5>t),
                min_gap_mm=row["min_gap"][0],peak_N=row["peak_N"],limit_rad=row["limit"],
                slack_steps=row["drive"]["slack_steps"],clipped=row["clipped"],
                **{"receipt_"+k:at.get(k,"") for k in labels},
                **{"peak_before_"+k:max((s[k] for s in before),default="") for k in labels},
                **{"peak_after_"+k:max((s[k] for s in after),default="") for k in labels})


if __name__=="__main__":
    base = Path(sys.argv[1])
    write(base/(sys.argv[2] if len(sys.argv)>2 else "halt-results.csv"),[record(f) for f in sorted(base.glob("halt-*/*.json"))])
