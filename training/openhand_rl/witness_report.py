"""Display raw PPM camera samples and audit the saved dual-camera batches."""
from base64 import b64encode
import json
from pathlib import Path
import sys
from .nine_audit import review

ROOT = Path(__file__).resolve().parents[1]/"artifacts"/"reduced18"


def exposure(path,angle,stamp,log):
    pixels = (path/f"angle{angle}.ppm").read_bytes().split(b"\n",3)[3]
    assert len(pixels)==320*160*3
    count = next(n for t,a,n,_ in log if a==angle and t==stamp)
    return f"""<figure><canvas width="320" height="160" data-rgb="{b64encode(pixels).decode()}"></canvas>
<figcaption>{angle}° · {count} visible cyan pixels</figcaption></figure>"""


def identity_check(row):
    c = row["config"]
    assert set(c["survey"])=={"48","63"}
    used = set()
    primary = dict(row["frames"])
    for ms,ok,spots in c["witness"]:
        if ok:
            assert len(spots)==5 and len(primary[ms])==4
            assert {s[0] for s in spots}=={"thumb","index","middle","ring","little"}
            assert len({s[1] for s in primary[ms]+spots})==1
            assert 0<=ms-spots[0][1]<=45
            used.add(ms)
    for cue in row["task"]:
        if cue["midi"] in row["ready"]:
            assert any(t not in used and len(spots)==5 and
                       140<=round(1000*cue["on"])-t<=210 and
                       any(s[0]==cue["name"] and abs(s[2]-cue["column"])<=8.005 for s in spots)
                       for t,spots in row["frames"])
    return len(used)


def render():
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TonyBot · Thumb visibility</title>
<style>body{background:#102027;color:#eefaff;font:16px system-ui;margin:5vh auto;padding:0 4vw;max-width:920px}
p{color:#c3dbdb;line-height:1.55}section{display:flex;flex-wrap:wrap;gap:18px}
figure{margin:0;flex:1;min-width:280px}canvas{width:100%;image-rendering:pixelated}
figcaption,small{color:#95ebc2}div{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:10px;border-bottom:1px solid #355057;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}.warn{color:#ffc694}</style>
<small>TONYBOT / 900 MS / SIMULATED RGB</small><h1>When the thumb disappears</h1>
<p>Each pair shows one physical pose. The detector requires 12 cyan pixels.
The second camera can confirm an identity. Only the original camera can authorize a strike.</p>"""
    for seed,stamp in [(20305500,1560),(20305103,3360)]:
        path = ROOT/"witness-optics"/str(seed)
        log = json.loads((path/"sweep.json").read_text())
        page += f"<h2>Capture at {stamp} ms · seed {seed}</h2><section>"
        page += "".join(exposure(path,a,stamp,log) for a in (48,63))+"</section>"
        for view in ("single","dual"):
            rows = [json.loads(f.read_text())["rows"][0] for f in
                    (ROOT/"witness-pair"/str(seed)/view).glob("*/*/*.json")]
            assert len(rows)==3
            if view=="dual":
                assert all(identity_check(r) for r in rows)
            page += f"<p>{view.capitalize()} camera setup · {sum(r['sustained'] for r in rows)}/3 sustained</p>"
    page += """<p>The earlier controller still touched G4 with the thumb and recontacted F4 in one jitter trial.
The updated controller passed that fixture across all three delivery modes.</p>"""
    page += "<h2>Mounting limits · paired 40 ms trials</h2><p>Selected by initial offset and gap only. Same four fixtures with and without the backup.</p>"
    for view in ("single","dual"):
        path = ROOT/"witness-edge"/view
        scores = review(path)
        count = sum(r[2] for r in scores)
        page += f"<p>{view.capitalize()} camera setup · {count}/4 strict scales</p>"
        if view=="dual":
            uses = sum(identity_check(json.loads(f.read_text())["rows"][0]) for f in path.glob("*/*/*.json"))
            page += f"<p>Accepted backup frames · {uses}</p>"
    for suffix,title in [("fresh","Fresh scales"),("repeat","Additional high-side scales"),("stop","Interrupted crossings")]:
        path = ROOT/("witness-"+suffix)
        table = review(path)
        alternate = sum(identity_check(json.loads(f.read_text())["rows"][0]) for f in path.glob("*/*/*.json"))
        score = "Clean aborts" if suffix=="stop" else "Strict scales"
        page += f"<h2>{title} · {sum(r[2] for r in table)}/{sum(r[3] for r in table)}</h2>"
        page += f"<p>Accepted backup frames · {alternate}</p><div><table><tr><th>Delivery</th><th>Mechanics</th><th>{score}</th><th>Min gap (mm)</th></tr>"
        for delay,case,n,total,gap,failures in table:
            page += f'<tr><td>{delay}</td><td>{case}</td><td>{n}/{total}</td><td class="{"warn" if gap<3 else ""}">{gap:.3f}</td></tr>'
        page += "</table></div>"
    return page+"""<p>Orange marks simulated finger clearance below 3 mm. Every geometry pair was checked at 0.5 ms intervals.
Clean aborts are musical failures. Hardware synchronization and real camera calibration remain unverified.</p>
<script>for(const c of document.querySelectorAll('canvas')){const raw=atob(c.dataset.rgb),ctx=c.getContext('2d'),
im=ctx.createImageData(320,160);for(let i=0,j=0;i<raw.length;){for(let k=0;k<3;k++)im.data[j++]=raw.charCodeAt(i++);
im.data[j++]=255}ctx.putImageData(im,0,0)}</script></html>"""


if __name__=="__main__":
    html = render()
    with Path(sys.argv[1]).open("x",encoding="utf8") as f:
        f.write(html)
