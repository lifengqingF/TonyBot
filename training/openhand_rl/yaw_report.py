"""Local report for the archived shoulder experiments."""
from pathlib import Path
import json
import sys
from .tempo_report import render

ROOT = Path(__file__).resolve().parents[1]/"artifacts"/"reduced18"


def plot():
    out = ['<h2>M12 applied current magnitude · 1,200 ms beat</h2>',
           '<svg viewBox="0 0 980 240" width="100%" style="font:15px system-ui" fill="#eee">']
    for a in (0,.25,.50,.675,.75):
        y = 200-225*a
        out.append(f'<path d="M65 {y}H940" stroke="#45606a"/><text x="5" y="{y+5}">{a}</text>')
    for i in range(10):
        out.append(f'<text x="{65+i*90}" y="224">{i}s</text>')
    for name,color in [("reference","#ffb368"),("stock","#eb8292"),("long","#95ebc2")]:
        row = json.loads((ROOT/f"yaw-{name}/00-scale.json").read_text())["rows"][0]
        points = " ".join(f"{65+.09*t:.1f},{200-225*abs(a):.2f}" for t,_,a,*_ in row["yaw"]["trace"])
        out.append(f'<polyline points="{points}" stroke="{color}" stroke-width="3" fill="none"/>')
    return "".join(out)+"""</svg><p>Seed 20298100 · 10 ms samples · amperes<br>
<span style="color:#ffb368">25 mm at 0.75 A</span> ·
<span style="color:#eb8292">25 mm capped at 0.675 A</span> ·
<span style="color:#95ebc2">42 mm capped at 0.675 A</span></p>
<p>All three stock derating trials exceeded the command limit for 5.134 s.
At 4.69–5.00 s the larger sector raises ideal shoulder reserve from 0.00555 to
0.12075 Nm compared with the original nominal drive. No external support torque was added.</p>
<p>All tables below use 42 mm. Long, check and fast-cool use 0.675 A.
Fast-normal uses 0.75 A. Seed 20298500 had a brief C5 contact interruption
at both caps. The paired replay is excluded from fresh counts.</p>"""


if __name__=="__main__":
    page = render([ROOT/("yaw-"+s) for s in ("long","check","fast-cool","fast-normal")])
    with Path(sys.argv[1]).open("x",encoding="utf8") as output:
        output.write(page.replace("</h1>","</h1>"+plot(),1))
