"""Nominal results, including failed revisions and maximum joint excursion."""
from pathlib import Path
import json
import sys
from .tempo_audit import audit
from .witness_report import identity_check,ROOT


def render():
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TonyBot · Nominal scale trials</title>
<style>body{background:#102027;color:#ecf6f5;font:16px system-ui;margin:5vh auto;padding:0 4vw;max-width:980px}
small,.ok{color:#95ebc2}p{color:#c3dbdb;line-height:1.55}div{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid #365058;white-space:nowrap;padding:9px;text-align:right}
td:first-child,th:first-child{text-align:left}.bad{color:#ffbd7e;background:#482d1d}</style>
<small>TONYBOT / 18 MOTORS / SIMULATION</small><h1>800 ms per note · nominal only</h1>
<p>Only the final two rows use the final D4 timing adjustment. Replay rows reuse earlier fixtures.
Event error includes key-on and key-off. Gap is the minimum over all ten finger pairs every 0.5 ms.
The 0.005 joint limit is evaluated in native model units.</p><div><table>
<tr><th>Run</th><th>First seed</th><th>Strict</th><th>Hold (ms)</th><th>Error (ms)</th><th>Gap (mm)</th><th>Joint</th></tr>"""
    for suffix in ("nominal","retime","held","confirm","fresh"):
        folder = ROOT/("eight-"+suffix)
        rows = [json.loads(f.read_text())["rows"][0] for f in sorted(folder.glob("*.json"))]
        summary = audit(folder)
        errors,holds = [],[]
        for r in rows:
            assert r["beat_ms"]==800 and r["config"]["delay_ms"]=="20" and r["config"]["spacing"]
            assert r["drive"]["amps"]<=.675 and len(r["config"]["pair_gaps"])==10
            identity_check(r)
            for j,(a,b) in enumerate(zip(r["events"][::2],r["events"][1::2])):
                t = 550+800*j
                holds.append(1000*(b["time_s"]-a["time_s"]))
                errors.extend([abs(1000*a["time_s"]-t),abs(1000*b["time_s"]-t-160)])
        ok = summary["sustained"]
        status = "ok" if ok==len(rows) else "bad"
        print(suffix,ok,len(rows),round(min(holds),1),round(max(holds),1),round(max(errors),1))
        page += (f'<tr class="{status}"><td>{suffix}</td><td>{rows[0]["config"]["seed"]}</td>'
                 f'<td>{ok}/{len(rows)}</td><td>{min(holds):.1f}–{max(holds):.1f}</td>'
                 f'<td>{max(errors):.1f}</td><td>{summary["min_gap_mm"]:.3f}</td>'
                 f'<td>{max(r["limit"] for r in rows):.6f}</td></tr>')
    return page+"""</table></div><p>20 ms delivery with nominal camera mounts, passive support and a 42 mm yaw sector.
The 900 ms tolerance and abort results do not transfer to this speed.</p></html>"""


if __name__=="__main__":
    html = render()
    with Path(sys.argv[1]).open("x",encoding="utf8") as f:
        f.write(html)
