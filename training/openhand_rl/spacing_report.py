"""Offline physical clearance, contact and delivery audit."""
from collections import Counter
from itertools import combinations
import json
import sys
from pathlib import Path
from html import escape
from .tempo_audit import strict
from .nine_audit import clean_abort
from .install_report import contained
from .witness_report import identity_check,ROOT

DIGITS = ["thumb","little","ring","middle","index"]
PAIRS = [a+"-"+b for a,b in combinations(DIGITS,2)]
COUNTS = {"check":6,"mount":30,"jitter":12,"backup":6,"stop":30,"early":6,"reserve":6}


def audit(path,kind):
    trials = [json.loads(p.read_text()) for p in sorted(path.glob("*/*/*.json"))]
    if len(trials)!=COUNTS[kind]:
        raise ValueError("incomplete batch")
    if any(t["sources"]!=trials[0]["sources"] for t in trials):
        raise ValueError("mixed source revisions")
    rows = [t["rows"][0] for t in trials]
    result = []
    for r in rows:
        c = r["config"]
        if not (c["spacing"] and c["lead"] and r["beat_ms"]==900 and
                c["cap_A"]==.675 and c["branches"]==44 and r["drive"]["amps"]<=.675):
            raise ValueError("unexpected protocol")
        gaps = c["pair_gaps"]
        if set(gaps)!=set(PAIRS) or min(v[0] for v in gaps.values())!=r["min_gap"][0]:
            raise ValueError("clearance accounting")
        identity_check(r)
        if kind=="backup":
            ms,names = c["mask_loss"]
            if len(names)!=5 or "thumb" not in names:
                raise ValueError("missing baseline exposure")
            receipt,accepted,alt = next(s for s in c["witness"] if s[0]==ms+40)
            sync = c["rig"]["transport"]=="sync"
            if sync!=accepted:
                raise ValueError("wrong witness decision")
            if not sync:
                if c["rig"]["transport"]=="skew":
                    assert len(alt)==5 and all(s[1]==ms-1 for s in alt)
                else:
                    assert not alt
                result.append(contained(r))
                continue
        if kind in ("stop","early","reserve"):
            result.append(clean_abort(r))
            continue
        for t,spots in r["frames"]:
            if any(not (35<=t-s[1]<=45 if kind=="jitter" else t-s[1]==40) for s in spots):
                raise ValueError("incorrect frame age")
        result.append(strict(r) if r["mode"]=="scale" else r["sustained"])
    return rows,result


def fmt(gap):
    cls = "bad" if gap<2.3 else "near" if gap<3 else "ok"
    return f'<td class="{cls}">{gap:.3f}</td>'


def render(groups):
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TonyBot · Finger clearance</title><style>
body{background:#102027;color:#ecf6f5;font:16px system-ui;margin:5vh auto;padding:0 4vw;max-width:940px}
small,.ok{color:#95ebc2}p{color:#c3dbdb;line-height:1.55}div{overflow:auto}table{border-collapse:collapse;width:100%}
td,th{font-variant-numeric:tabular-nums;border-bottom:1px solid #365058;white-space:nowrap;padding:9px;text-align:right}
td:first-child,th:first-child{text-align:left}.near{color:#ffc679}.bad{background:#6d3932}</style>
<small>TONYBOT / 900 MS / SIMULATION</small><h1>Minimum finger separation</h1>
<p>All 16 geometry combinations per finger pair were checked every 0.5 ms.
Red marks gaps below 2.3 mm and amber marks gaps below 3 mm. These are review
thresholds only. Collision detection and strike scoring remain unchanged.</p>
<h2>New full scales · minimum gap in mm</h2><div><table><tr><th>Finger pair</th>
<th>Five camera positions</th><th>35–45 ms jitter</th></tr>"""
    for pair in PAIRS:
        page += "<tr><td>"+escape(pair.replace("-"," / "))+"</td>"
        for group in ("mount","jitter"):
            page += fmt(min(r["config"]["pair_gaps"][pair][0] for r in groups[group][0]))
        page += "</tr>"
    page += """</table></div><h2>Protocol checks</h2><div><table><tr><th>Batch</th>
<th>Expected outcomes met</th><th>Closest pair</th><th>Gap (mm)</th></tr>"""
    for name,(rows,flags) in groups.items():
        gap = min(r["min_gap"] for r in rows)
        pair = " / ".join(g.split("_")[0] for g in gap[2:])
        page += f"<tr><td>{name}</td><td>{sum(flags)}/{len(flags)}</td><td>{pair}</td>{fmt(gap[0])}</tr>"
    return page+"""</table></div>
<p>Check replays six development cases. Mount and jitter require sustained full scales.
Backup requires two successful synchronized recoveries and four clean aborts after deliberately
dropping the primary thumb observation. Stop requires clean aborts in interrupted crossings. Early repeats the early-stop subset with a wider opening. Reserve tests that gesture on new fixtures.
An abort never counts as a musical pass.</p><p>Fixtures repeat across conditions.
Camera data does not establish real physical clearance.</p></html>"""


if __name__=="__main__":
    groups = {n:audit(ROOT/("spacing-"+n),n) for n in COUNTS}
    for n,(rows,flags) in groups.items():
        print(n,sum(flags),len(rows),min(r["min_gap"] for r in rows))
    with Path(sys.argv[1]).open("x",encoding="utf8") as out:
        out.write(render(groups))
