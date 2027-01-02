"""Commissioning analysis only. Classify observed responses, never infer timing."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from .probe_audit import observe


def estimate(trace):
    rows = trace["rows"]
    current = trace["current"]
    if trace["trip"] is not None or len(rows)!=426 or len(current)!=3001:
        return None
    if any(not ok or s!=6300+4*i or t!=s+8 for i,(s,t,_,z,ok,*_) in enumerate(rows)):
        return None
    if any(t!=6400+i*.5 for i,(t,_,_) in enumerate(current)):
        return None
    t = np.arange(6400,7901,4)
    amps = np.asarray([a for _,_,a in current],float)
    z = np.asarray([r[3] for r in rows[25:401]],float)
    if not np.isfinite(z).all() or not np.isfinite(amps).all() or max(abs(amps))>.4:
        return None
    a = amps[::8]
    rest = z[t<6600]
    z = z-np.median(rest)
    band = max(.10,3*1.483*np.median(abs(rest-np.median(rest))))
    if abs(np.median(z[t>=7800]))>.15 or max(z)>2.5 or min(z)<-.35:
        return None
    low = (t>=7030)&(t<=7068)
    high = (t>=7170)&(t<=7212)
    if abs(np.median(a[low])-.365)>.01 or abs(np.median(a[high])-.39)>.01:
        return None
    early = np.median(z[high])
    smooth = np.median(np.lib.stride_tricks.sliding_window_view(z,5),axis=1)
    peak = max(smooth[(t[2:-2]>=7170)&(t[2:-2]<=7550)])
    up = (t<7070)&(a>=.18)&(a<=.3)
    down = (t>=7216)&(a>=.18)&(a<=.3)
    step = (t>=7070)&(t<=7170)
    slopes = []
    for mask in (up,step,down):
        if mask.sum()<4 or np.ptp(a[mask])<.015:
            return None
        slopes.append(float(np.polyfit(a[mask],z[mask],1)[0]))
    label = "abstain"
    if early-band>.25:
        label = "early"
    elif early+band<.25:
        if peak-band>.25:
            label = "delayed"
        elif peak+band<.25:
            label = "unresolved_motion"
    return dict(response=label,band_mm=float(band),low_mm=float(np.median(z[low])),
                high_mm=float(early),peak_mm=float(peak),slopes_mm_A=slopes,
                loop_mm=float(np.median(z[down])-np.median(z[up])),
                max_rate_mm_s=float(max(smooth[5:]-smooth[:-5])*50))


def export(path):
    evidence = observe(path)
    raw = path.read_bytes()
    trace = json.loads(raw)["rows"][0]["config"]["patch"]
    sig = estimate(trace)
    spans = evidence["spans"]
    veto = (len(spans)!=1 or spans[0][2:]!=["index_pad","piano_key_74_surface_0"]
            or evidence["events"] or evidence["occluded"] or evidence["clip"]
            or evidence["slack"] or evidence["pad"]>1 or evidence["joint"]>.005
            or evidence["peak_force"]>4 or set(evidence["faults"])-{"commissioning","sequence"})
    return dict(file=path.as_posix(),sha256=hashlib.sha256(raw).hexdigest(),
                veto=bool(veto),estimate=None if veto else sig)


if __name__=="__main__":
    records = [export(p) for group in sys.argv[2:]
               for p in sorted(Path("artifacts/reduced18",group).glob("*.json"))]
    with open(sys.argv[1],"x") as out:
        json.dump(records,out,indent=2,allow_nan=False)
    for r in records:
        print(r["file"],r["veto"],r["estimate"])
