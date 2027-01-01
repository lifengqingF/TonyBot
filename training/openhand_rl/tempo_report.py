"""Generate a local-only HTML comparison from archived full-scale trajectories."""
import argparse
import html
import json
from pathlib import Path
from .tempo_audit import audit,strict


def stage(path):
    report = audit(path)
    data = [json.loads(f.read_text()) for f in sorted(path.glob("*.json"))]
    rows = [d["rows"][0] for d in data]
    if any(r["mode"]!="scale" or d["fault"] for r,d in zip(rows,data)):
        raise ValueError("use only ordinary octave batches")
    status = "Qualified" if report["stage_pass"] else "Held"
    lines = [f"<section><h2>{report['beat']:,} ms · {status}</h2>",
             f"<p>{html.escape(path.name)} · {len(rows)} trials · {report['passed']} passed the sequence · "
             f"{report['sustained']} passed with continuous contact</p>",
             f"<p>Peak force {report['peak_N']:.3f} N · Closest sampled finger surfaces "
             f"{report['min_gap_mm']:.2f} mm</p>",
             "<h3>Strike error in milliseconds</h3><div><table><tr><th>Seed</th>"]
    for name in "C4 D4 E4 F4 G4 A4 B4 C5".split():
        lines.append(f"<th>{name}</th>")
    lines.append("<th>Result</th></tr>")
    for row in rows:
        lines.append(f"<tr><td>{int(row['config']['seed'])}</td>")
        for c in row["task"]:
            pairs = [e for e in row["events"] if e["midi"]==c["midi"]]
            if [e["type"] for e in pairs]!=["key_on","key_off"]:
                lines.append("<td class=miss>—</td>")
                continue
            on,off = (e["time_s"]*1000 for e in pairs)
            distance = on-c["on"]*1000
            intervals = sum(s[2]==c["name"]+"_pad" and s[3].startswith("piano_key_"+str(c["midi"])+"_")
                            for s in row["contacts"])
            ok = max(abs(distance),abs(off-c["on"]*1000-160),abs(off-on-160))<=20.000001
            flag = "ok" if ok and intervals==1 else "miss"
            lines.append(f'<td class="{flag}" title="Hold {off-on:.1f} ms, {intervals} intervals">{distance:+.1f}</td>')
        label = "Pass" if strict(row) else "Contact gap" if row["passed"] else ", ".join(row["faults"])
        lines.append(f"<td>{html.escape(label)}</td></tr>")
    lines.append("</table></div><details><summary>Motor reserves at peak demand</summary><div><table>"
                 "<tr><th>Motor</th><th>Used A</th><th>Spare A</th><th>Spare mNm</th>"
                 "<th>Spare V</th><th>Travel left, rad</th></tr>")
    for i,(name,metrics) in enumerate(report["headroom"].items(),1):
        used = max(r["motors"][name]["peak_A"] for r in rows)
        lines.append(f"<tr><td>M{i} {html.escape(name.replace('_',' '))}</td><td>{used:.4f}</td>"
                     f"<td>{metrics['reserve_A']:.4f}</td><td>{1000*metrics['reserve_Nm']:.2f}</td>"
                     f"<td>{metrics['reserve_V']:.2f}</td><td>{metrics['reserve_rad']:.2f}</td></tr>")
    lines.append("</table></div></details></section>")
    return "".join(lines)


def render(paths):
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TonyBot · Octave tempo trials</title>
<style>
body{background:#102027;color:#ecf6f5;font:16px system-ui;margin:6vh auto;padding:0 4vw;max-width:1050px}
small,p{color:#b0c9cc}p{line-height:1.5}section{padding:12px 0 25px;border-top:1px solid #53747a}
summary{color:#91dbd1;cursor:pointer;padding-top:20px}div{overflow:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:9px;border-bottom:1px solid #355057;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}td.ok{color:#95ebc2}td.miss{color:#ffbd7e;background:#452f22}
</style><small>TONYBOT / 18 MOTORS / SIMULATION</small><h1>Octave tempo trials</h1>
<p>Each row is a new fixture. Positive errors mean late strikes. Amber flags timing,
hold or contact issues. Hover over a note to inspect its hold and contact intervals.
Qualification requires all eight trials to pass with uninterrupted contact.</p>""" + "".join(
        stage(p) for p in paths) + """<p>Simulated camera and 95% ideal arm support.
Reserves refer to modeled limits, not measured hardware margins. Independent peak values
can occur at different times. Camera-loss tests are separate.</p></html>"""


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("directories",type=Path,nargs="+")
    args = parser.parse_args()
    payload = render(args.directories)
    with args.output.open("x",encoding="utf8") as f:
        f.write(payload)
