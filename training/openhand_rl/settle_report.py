"""Audit actual physics samples offline. No telemetry enters the policy."""
from pathlib import Path
import json
import sys
from .axis_report import write
from .reduced_phase_report import outcomes


def skin(samples,phase):
    """Optimistic 1 kHz, 2 ms delayed normal-force channel, 20 mN code, 4 N FS."""
    for x in samples[phase::2]:
        yield (x["ms"]+2, min(200,max(0,round(x["force_N"]/.02))))


def report(path):
    r = json.loads(path.read_text())["rows"][0]
    phase,metrics = outcomes(r)
    x = r["config"]["g4"]
    drop = r["config"]["drop"]
    stamp = drop[0] if drop else 4150
    # The evaluator captures a full window even when another note aborts.
    # Do not substitute an inactive trace for a missing G4 observation.
    before = [z for z in x if z["ms"]<stamp] if 3900<=stamp<=4500 else []
    at = next((z for z in x if z["ms"]==stamp),{})
    first = next((z for z in x if z["gap_mm"]<=0),{})
    def peak(name):
        return max((z[name] for z in before if z[name] is not None),default="")
    return dict(batch=path.parent.name,trial=path.stem,seed=r["config"]["seed"],
                phase=phase,**{k:metrics.get(k,"") for k in
                              ("strict","clean","identity_at_receipt","onset","contact")},
                faults=" ".join(r["faults"]),events=len(r["events"]),
                g4_spans=sum(c[2]=="index_pad" and c[3]=="piano_key_67_surface_0" for c in r["contacts"]),
                peak_N=r["peak_N"],gap_mm=r["min_gap"][0],
                peak_reaction_mNm=abs(r["config"]["route"]["m1_peaks"]["reaction_mNm"]["reaction_mNm"]),
                first_ms=first.get("ms",""),first_closing_mm_s=first.get("closing_mm_s",""),
                first_rotor_mJ=first.get("rotor_mJ",""),
                snapshot_ms=at.get("ms",""),
                **{"at_"+k:at.get(k,"") for k in ("line_mJ","differential_mJ","rotor_mJ","pad_mJ",
                                                    "gap_mm","closing_mm_s","depth_mm","key_velocity_mm_s")},
                **{"peak_pre_"+k:peak(k) for k in ("line_mJ","differential_mJ","rotor_mJ","pad_mJ","closing_mm_s")},
                **{"skin_zero_codes_"+str(i):sum(code==0 for t,code in skin(x,i) if 4155<=t-2<=4175)
                   if not drop else "" for i in (0,1)})


if __name__=="__main__":
    root = Path(sys.argv[1])
    write(root/"g4-results.csv",[report(f) for f in sorted(root.glob("g4-*/*.json"))])
