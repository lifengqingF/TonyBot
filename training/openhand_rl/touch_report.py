"""Offline touchdown, timing and trip audits. No dependencies from control."""
import json
import sys
from pathlib import Path
from .axis_report import write
from .reduced18_group_trip import score


def metrics(row,n):
    g = row["config"]
    thumb = n!=67
    pad = "thumb_pad" if thumb else "index_pad"
    contact = [c for c in row["contacts"] if c[2]==pad and c[3].startswith(f"piano_key_{n}_")]
    t = contact[0][0]*.5 if contact else None
    events = [x for x in row["events"] if x["midi"]==n]
    def first(kind):
        return next((e for e in events if e["type"]==kind),{})
    on,off = first("key_on"),first("key_off")
    def ms(e):
        return round(e["time_s"]*1000,3) if e else None
    a,b = ms(on),ms(off)
    target = {60:550,65:3250,67:4150}[n]
    u = g["thumb_return"]
    def pre(samples):
        return next((x for x in samples if t is not None and x[0]==t-.5),None)
    x = pre(u["trace"] if thumb else g["index_touch"])
    samples = g.get("thumb_touch",[]) if thumb else g["index_touch"]
    support = pre(samples) if thumb else None
    depth = [p[1 if thumb else 5] for p in samples if abs(p[0]-target)<190]
    line = diff = rotor = speed = None
    if x:
        if thumb:
            line,rotor,speed = x[6],x[8],x[3]
            diff = 250*(x[4]-x[5])**2/u["k"]
        else:
            speed,line,diff,rotor = x[1:5]
    return dict(midi=n,first_contact_ms=t,spans=len(contact),on_ms=a,off_ms=b,
                on_err_ms=None if a is None else a-target,
                off_err_ms=None if b is None else b-target-160,
                hold_ms=b-a if a is not None and b is not None else None,
                on_depth_mm=on.get("depth_mm"),off_depth_mm=off.get("depth_mm"),
                velocity_mm_s=on.get("velocity_mm_s"),window_depth_mm=max(depth,default=None),
                speed_rad_s=speed,rotor_mJ=rotor,diff_mJ=diff,
                common_mJ=None if x is None else line-diff,
                m9_rad_s=support[2] if support else None,m10_rad_s=support[3] if support else None,
                m9_diff_mJ=support[4] if support else None,m10_diff_mJ=support[5] if support else None)


def collect(base):
    results,notes = [],[]
    for file in sorted(base.glob("touch-*/*.json")):
        row = json.loads(file.read_text())["rows"][0]
        g = row["config"]
        u = g["thumb_return"]
        tag = dict(batch=file.parent.name,case=file.stem,seed=g["seed"],wave=g["wave"],
                   trip_us=g["inner"]["trip_us"])
        a = score(row)
        results.append(dict(**tag,strict=a["strict"],contained=a.get("contained"),
                            after_trip=a.get("after_trip"),new_spans=a.get("new_spans"),
                            late=len(row["late_contacts"]),faults=" ".join(row["faults"]),
                            peak_N=row["peak_N"],slack_steps=row["drive"]["slack_steps"],
                            min_M11_N=u["min_N"],end_F4_N=u["end_F4_N"],end_F4_mm=u["end_F4_mm"],
                            peak_request_A=max(x["request_A"] for x in row["motors"].values()),
                            peak_tracked_A=max(x["peak_current_A"] for x in g["inner"]["axes"].values())))
        for midi in (60,65,67):
            notes.append(dict(**tag,**metrics(row,midi)))
    write(base/"touch-summary.csv",results)
    write(base/"touch-notes.csv",notes)


if __name__=="__main__":
    collect(Path(sys.argv[1]))
