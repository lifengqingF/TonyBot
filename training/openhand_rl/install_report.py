"""Confirm synchronized fallback and raw primary permission from saved trials."""
from pathlib import Path
from html import escape
import sys
import json
from .tempo_audit import strict
from .witness_report import ROOT,identity_check


def contained(row):
    t = row["abort"]
    return (t is not None and not row["passed"] and not row["late_contacts"]
            and set(row["faults"])=={"identity","sequence","unready"}
            and not any(a*.0005>t for a,b,p,k in row["contacts"])
            and not any(e["time_s"]>t and e["type"]=="key_on" for e in row["events"]))


def check(row):
    c = row["config"]
    transport = c["rig"]["transport"]
    primary = dict(row["frames"])
    identity_check(row)
    if c["cap_A"]!=.675 or c["branches"]!=44 or row["beat_ms"]!=900:
        raise ValueError("unexpected mechanics")
    for t,spots in row["frames"]:
        if any(s[1]!=t-40 for s in spots):
            raise ValueError("unexpected primary timing")
    for t,accepted,alt in c["witness"]:
        if len(primary[t])!=4:
            raise ValueError("backup should only cover the thumb")
        if transport=="skew" and (not alt or any(s[1]!=t-41 for s in alt)):
            raise ValueError("wrong skew")
        if transport=="missing" and alt:
            raise ValueError("unexpected image")
        if transport!="sync" and accepted:
            raise ValueError("invalid fallback")
    if transport!="sync":
        return bool(c["witness"]) and contained(row)
    return strict(row) if row["mode"]=="scale" else row["sustained"]


def audit(root):
    outcome = []
    for group in ("sync","mount","pilot","fresh"):
        fixtures = None
        source = None
        for folder in sorted((root/("install-"+group)).iterdir()):
            rows,keys = [],[]
            for path in sorted(folder.glob("*/*.json")):
                payload = json.loads(path.read_text())
                if source is None:
                    source = payload["sources"]
                if source!=payload["sources"]:
                    raise ValueError("source mismatch")
                row = payload["rows"][0]
                c = row["config"]
                if c.get("lead",False)!=(group in ("pilot","fresh")):
                    raise ValueError("wrong controller")
                keys.append((path.parent.name,c["seed"],c["fixture"],c["offset"],c["gap"],c["down"],c["stiffness"]))
                rows.append(row)
            if fixtures is None:
                fixtures = keys
            if fixtures!=keys or len(rows)!=(2 if group=="sync" else 6):
                raise ValueError("unmatched trials")
            outcome.append((group,folder.name,rows,[check(r) for r in rows]))
    return outcome


def render(groups):
    text = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>TonyBot · Camera installation</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{background:#102027;color:#ecf6f5;font:16px system-ui;margin:5vh auto;padding:0 4vw;max-width:970px}
small{color:#95ebc2}p{color:#c3dbdb;line-height:1.6}div{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid #355057;white-space:nowrap;padding:10px;text-align:right}
td:first-child,th:first-child{text-align:left}.gap{color:#ffd597}.bad{background:#722d3f}</style>
<small>TONYBOT / 900 MS / MECHANICAL SIMULATION</small><h1>Camera installation checks</h1>
<p>One E4–G4 crossing and one full scale deliberately exercise thumb recovery.
With missing or skewed exposures the expected result is a latched abort without subsequent strikes or contacts.
Those stops are musical failures. All primary images arrive after 40 ms.</p>"""
    for group,heading in (("sync","Backup timing"),("mount","Original controller"),("pilot","Matched rightward shift with thumb correction"),("fresh","New fixtures with thumb correction")):
        text += f"<h2>{heading}</h2>"
        if group=="mount":
            text += "<p>Two matched fixtures at each of three mechanical profiles. Left and right shift both views by 0.5 mm. Steep and shallow change elevation by 1°. The raw strike window stays fixed.</p>"
        if group=="pilot":
            text += "<p>The correction uses the middle, ring and little fingers to measure approach lag. It changes only thumb motor current before F4. The same seed pair is reused here.</p>"
        if group=="fresh":
            text += "<p>Two new fixtures with the same mechanical profiles at all five camera placements. Each seed appears in 15 trials.</p>"
        text += "<div><table><tr><th>Case</th><th>Expected</th><th>Met</th><th>Min gap (mm)</th><th>Peak (N)</th></tr>"
        for key,name,rows,flags in groups:
            if key!=group:
                continue
            goal = "Clean stop" if name in ("skew","missing") else "Sustained"
            gap = min(r["min_gap"][0] for r in rows)
            cls = "bad" if not all(flags) else ""
            text += f'<tr class="{cls}"><td>{escape(name)}</td><td>{goal}</td><td>{sum(flags)}/{len(rows)}</td><td class="gap">{gap:.3f}</td><td>{max(r["peak_N"] for r in rows):.3f}</td></tr>'
            for r,ok in zip(rows,flags):
                if not ok:
                    text += f'<tr><td colspan="5">{r["config"]["seed"]} · {escape(", ".join(r["faults"]) or "contact gap")}</td></tr>'
        text += "</table></div>"
    return text+"<p>Every-step clearance is evaluator geometry. The camera cannot measure this gap directly. No hardware rating follows from these experiments.</p></html>"


if __name__=="__main__":
    groups = audit(ROOT)
    with Path(sys.argv[1]).open("x",encoding="utf8") as f:
        f.write(render(groups))
    for group,name,rows,flags in groups:
        print(group,name,sum(flags),len(flags))
