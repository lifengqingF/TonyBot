"""Audit matched scales without importing the simulation."""
import argparse
import json
from pathlib import Path
from html import escape
from .tempo_audit import strict


def audit(path):
    batches = {}
    sources = profile = None
    for folder in sorted(p for p in path.iterdir() if p.is_dir()):
        runs = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
        if not runs:
            raise ValueError(f"empty profile {folder.name}")
        if sources is None:
            sources = runs[0]["sources"]
            delay = runs[0]["rows"][0]["config"].get("delay_ms",20)
            profile = runs[0]["rows"][0]["config"]["profile"]
            if profile not in ("clearance","spread","capture","approach"):
                raise ValueError("unsupported profile")
        if any(d["sources"]!=sources or d["fault"] or len(d["rows"])!=1 for d in runs):
            raise ValueError("mixed source or fault injection")
        rows = [d["rows"][0] for d in runs]
        f = rows[0]["config"]["fixture"]
        for r in rows:
            c = r["config"]
            if c.get("delay_ms",20)!=delay:
                raise ValueError("mixed camera delay")
            if profile in ("capture","approach"):
                if not r["frames"] or any(t-s[1]!=delay for t,spots in r["frames"] for s in spots):
                    raise ValueError("camera timestamp mismatch")
            if (c["fixture"]!=f or c["branches"]!=44 or c["profile"]!=profile
                    or c["cap_A"]!=.675 or c["yaw_mm"]!=42 or r["beat_ms"]!=1000):
                raise ValueError("mixed protocol")
        batches[folder.name] = rows
    def keys(rows):
        return [tuple(r["config"][k] for k in ("seed","offset","gap","stiffness","down")) for r in rows]
    fixtures = keys(batches["reference"])
    if len({x[0] for x in fixtures})!=len(fixtures) or any(keys(rs)!=fixtures for rs in batches.values()):
        raise ValueError("unmatched fixtures")
    return batches


def passed(r):
    return strict(r) and r["drive"]["amps"]<=.675 and not r["yaw"]["limited_steps"]


def render(batches):
    sections = []
    for name,rows in batches.items():
        f = rows[0]["config"]["fixture"]
        gap = min(r["min_gap"][0] for r in rows)
        thumb = min(r["config"]["thumb_index_mm_ms_geoms"][0] for r in rows)
        ring = min(r["config"].get("ring_little_mm_ms_geoms",[float("inf")])[0] for r in rows)
        ok = sum(map(passed,rows))
        problems = [str(r["config"]["seed"])+" "+(", ".join(r["faults"]) or "contact gap")
                    for r in rows if not passed(r)]
        fields = [name,f['friction_N'],f['damping_Ns_m'],*[f"{(f[k]-1)*100:+.0f}%" for k in
                  ("bias","rate","radius","yaw")],f"{ok}/{len(rows)}",f"{thumb:.3f}",f"{ring:.3f}" if ring!=float("inf") else "—",f"{gap:.3f}"]
        status = "fail" if problems else "warn" if min(thumb,ring,gap)<2 else "watch" if min(thumb,ring,gap)<3 else "ok"
        sections.append(f'<tr class="{status}">'+''.join(f'<td>{escape(str(x))}</td>' for x in fields)+'</tr>')
        if problems:
            sections.append('<tr><td colspan="11">'+escape(" · ".join(problems))+'</td></tr>')
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TonyBot · Mechanical tolerances</title>
<style>body{background:#102027;color:#ecf6f5;font:16px system-ui;margin:5vh auto;padding:0 4vw;max-width:1100px}
p{color:#c3dbdb;line-height:1.5}div{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:10px;border-bottom:1px solid #355057;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}tr.ok{color:#95ebc2}tr.warn{background:#59341b}
tr.watch{color:#f7d495}tr.fail{background:#632c37}</style>
<small>TONYBOT / 18 MOTORS / SIMULATION</small><h1>Mechanical tolerances at 1,000 ms per note</h1>
<p>Each row reuses the same fixtures. All runs cap current at 0.675 A.
Only the eight passive branches receive friction (N) and damping (N·s/m).
Radius refers to those branches. Yaw refers to the driven shoulder sector.</p>
<p>Red marks a strict failure. Orange flags gaps under 2 mm and yellow flags gaps under 3 mm.
Neither warning changes acceptance. Thumb–index and ring–little gaps use 0.5 ms samples.
All-finger gaps use 20 ms samples. Both are in mm.</p>
<div><table><tr><th>Profile</th><th>Friction</th><th>Damping</th><th>Bias</th>
<th>Rate</th><th>Radius</th><th>Yaw</th><th>Strict</th><th>Thumb–index</th><th>Ring–little</th><th>All</th></tr>""" + "".join(sections) + """</table></div>
<p>The sector model uses constant moment arms. No collision geometry represents cables, flanges or shafts.
Fixture counts describe a sensitivity screen and cannot predict hardware reliability.</p></html>"""


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    batches = audit(args.directory)
    with args.output.open("x",encoding="utf8") as f:
        f.write(render(batches))
    print({name:sum(map(passed,rows)) for name,rows in batches.items()})
