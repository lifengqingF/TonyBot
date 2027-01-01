"""Local-only paired development and independent scale reports."""
from pathlib import Path
import json
import sys
from .tempo_report import render

ROOT = Path(__file__).resolve().parents[1]/"artifacts"/"reduced18"


def report():
    dirs = [ROOT/("balance-"+suffix) for suffix in
            ("nominal","cool","fast-cool","fast-normal")]
    page = render(dirs).replace("95% ideal arm support",
        "passive coupled springs with zero body gravity compensation")
    intro = """<h2>42 mm shoulder · passive support</h2>
<p>18 current-controlled rotors, 36 driven tendon branches and 8 passive
branches. Nominal and normal mean 0.75 A. Cool means 0.675 A.
Only camera measurements enter the controller. Clearance is evaluator-only.</p>
<h3>Matched development fixture 20298500 · 1,000 ms</h3>
<table><tr><th>Revision</th><th>Min thumb–index</th><th>C5 intervals</th><th>F4 hold</th></tr>"""
    for label,suffix in [("Original pulses","bal-dev"),("First change","clr-dev"),("Final change","b-dev")]:
        row = json.loads((ROOT/("balance-"+suffix)/"00-scale.json").read_text())["rows"][0]
        gap = row["config"]["thumb_index_mm_ms_geoms"][0]
        count = sum(c[2]=="little_pad" for c in row["contacts"])
        hold = 1000*(row["events"][7]["time_s"]-row["events"][6]["time_s"])
        intro += f"<tr><td>{label}</td><td>{gap:.2f} mm</td><td>{count}</td><td>{hold:.1f} ms</td></tr>"
    gaps = [json.loads(f.read_text())["rows"][0]["config"]["thumb_index_mm_ms_geoms"][0]
            for d in dirs[2:] for f in d.glob("*.json")]
    intro += f"""</table><p>First change exceeded the 180 ms hold limit.
Fresh one-second trials below reached a minimum thumb–index gap of {min(gaps):.2f} mm,
measured every 0.5 ms. All-finger gaps in the tables are sampled every 20 ms.
Development fixtures are excluded from qualification.</p>"""
    return page.replace("</h1>","</h1>"+intro,1)


if __name__=="__main__":
    with Path(sys.argv[1]).open("x",encoding="utf8") as f:
        f.write(report())
