"""Local comparison of scale runs and camera fault containment."""
from pathlib import Path
import sys
from html import escape
from .nine_audit import review


def render(paths):
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TonyBot · 900 ms trials</title>
<style>body{background:#102027;color:#eefaff;font:16px system-ui;margin:5vh auto;padding:0 4vw;max-width:960px}
p{color:#c3dbdb;line-height:1.55}div{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:10px;border-bottom:1px solid #355057;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}tr.ok{color:#95ebc2}tr.warn{background:#59341b}
tr.watch{color:#f7d495}tr.fail{background:#632c37}small{color:#a2bdbd}</style>
<small>TONYBOT / 18 MOTORS / SIMULATION</small><h1>900 ms per note</h1>
<p>Each batch pairs mechanical profiles on the same seeds. StackLo and stackHi
include signed spring and yaw errors plus passive cable losses. Jitter varies delivery from 35 to 45 ms.</p>
<p>Orange marks a gap under 2 mm. Yellow marks a gap under 3 mm. Red marks failed cases.
Gaps use physical geometry, sampled every 0.5 ms for selected finger pairs and 20 ms for the rest.
An early abort shortens the movement and can leave a large gap.</p>"""
    for path in paths:
        data = review(path)
        faults = data[0][0] not in ("20","40","jitter")
        score = "Clean aborts" if faults else "Strict scales"
        page += f"<h2>{escape(path.name)} · {sum(d[2] for d in data)}/{sum(d[3] for d in data)}</h2>"
        if faults:
            page += "<p>All fault trials deliberately fail the musical task. Clean aborts are scored separately.</p>"
        page += f"<div><table><tr><th>Delivery</th><th>Mechanics</th><th>{score}</th><th>Min gap (mm)</th></tr>"
        for delay,case,ok,count,gap,errors in data:
            cls = "fail" if errors else "warn" if gap<2 else "watch" if gap<3 else "ok"
            page += f"<tr class={cls}><td>{escape(delay)}</td><td>{escape(case)}</td><td>{ok}/{count}</td><td>{gap:.3f}</td></tr>"
            for seed,labels in errors:
                page += f'<tr><td colspan="4">{seed} · {escape(", ".join(labels) or "contact interrupted")}</td></tr>'
        page += "</table></div>"
    return page+"<p>Local sensitivity study only. No hardware safety or endurance qualification.</p></html>"


if __name__=="__main__":
    page = render([Path(p) for p in sys.argv[2:]])
    with Path(sys.argv[1]).open("x",encoding="utf8") as f:
        f.write(page)
