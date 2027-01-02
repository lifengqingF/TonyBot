"""Offline mechanical attribution. No model fields feed current generation."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path("artifacts/reduced18")


def geometry(k,turns):
    # Two nominal halves in series with the housing. Both antagonists adjusted.
    rate = 1/(1/k+1/12000)
    travel = .75*turns
    delta = rate*travel*.001
    return dict(equivalent_N_m=rate,mm_per_ferrule=travel,increment_N=delta,
                neutral_N=4.8+delta,neutral_pair_mJ=1000*(4.8+delta)**2/rate,
                common_arm_delta_mNm=.2*delta)


def read(path):
    return json.loads(path.read_text())["rows"][0]


def result(path,level):
    r = read(path)
    c = r["config"]
    d = c["route"]
    m = r["motors"]["index_flex"]
    peak = d["m1_peaks"]
    f = c["fixture"]
    g,i = (next((x for x in c["performed"] if x["key"]==note),{}) for note in (79,74))
    return dict(file=path.as_posix(),level=level,strict=r["sustained"],faults=r["faults"],
                g_on=g.get("on_ms"),g_hold=g.get("hold_ms"),g_pad=c.get("pad_peaks",{}).get("little",[0])[0],
                d_on=i.get("on_ms"),d_hold=i.get("hold_ms"),d_pad=c.get("pad_peaks",{}).get("index",[0])[0],
                d_spans=sum(a=="index_pad" and b.startswith("piano_key_74_") for _,_,a,b in r["contacts"]),
                contacts=len(r["contacts"]),events=len(r["events"]),force=r["peak_N"],pad=r["penetration_mm"],
                turn=f["trim_turns"],drag=f["drag_scale"],**geometry(c["stiffness"],f["trim_turns"]),
                return_in_min=d["limits"]["index_flex_return_in_N"][0],
                return_out_min=d["limits"]["index_flex_return_out_N"][0],
                pull_max=d["limits"]["index_flex_pull_in_N"][1],
                reaction_mNm=abs(peak["reaction_mNm"]["reaction_mNm"]),
                motor_mNm=c["inner"]["axes"]["index_flex"]["peak_torque_mNm"],
                current=m["peak_A"],rms=m["rms_A"],reserve=m["reserve_A"],
                payout_mm=abs(peak["payout_mm"]["payout_mm"]),speed=abs(peak["speed_rad_s"]["speed_rad_s"]),
                all_line_N=r["drive"]["tension_N"],joint=r["limit"],gap=r["min_gap"][0],
                slack=r["drive"]["slack_steps"],clip=r["clipped"],
                nearest_mm=1000*c["reverse"]["nearest_m"][0] if "reverse" in c else None)


def replay(old,new):
    a,b = read(old),read(new)
    return (all(a[k]==b[k] for k in ("events","contacts","faults","motors","drive","peak_N","limit",
                                      "penetration_mm","min_gap","sustained"))
            and all(a["config"][k]==b["config"][k] for k in ("pad_peaks","performed","chain","impact")))


def factors():
    for seed,delay,check in ((20316000,20,50),(20316001,40,46)):
        for g in (46,50,54):
            prefix = f"fixed-{seed}-reference-{delay}-0-soft48_{g}"
            for level,folder in (("base","beam-fresh"),("mass",None),("compliance",None),("pair","beam-pair")):
                new = ROOT/"trim-factor"/(prefix+"-"+level+"-normal.json")
                old = ROOT/folder/(prefix+"-normal.json") if folder else None
                row = result(old or new,level)
                if old and check==g:
                    row.update(replay_file=new.as_posix(),exact=replay(old,new))
                yield row


if __name__=="__main__":
    rows = list(factors())
    for name in ("air","trim"):
        for path in sorted((ROOT/("trim-"+name)).glob("*.json")):
            rows.append(result(path,name))
    with open(sys.argv[1],"x",newline="") as out:
        w = csv.DictWriter(out,list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows))
