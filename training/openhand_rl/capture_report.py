"""Check paired RGB timing trials independently of the physics runner."""
import argparse
from pathlib import Path
import json
from .tolerance_report import audit,passed,render


def verify(pair):
    a,b = pair
    if set(a)!=set(b):
        raise ValueError("different mechanical profiles")
    for case,rows in a.items():
        for first,second in zip(rows,b[case],strict=True):
            for k in ("seed","gap","offset","stiffness","down","fixture","profile"):
                if first["config"][k]!=second["config"][k]:
                    raise ValueError("different fixtures")
            for delay,row in zip((20,40),(first,second)):
                if row["config"]["delay_ms"]!=delay or row["config"]["profile"] not in ("capture","approach"):
                    raise ValueError("wrong delay or controller")
                frames = row["frames"]
                if [t for t,_ in frames]!=list(range(delay,8250,20)):
                    raise ValueError("unexpected cadence")
                for t,spots in frames:
                    if any(s[1]!=t-delay for s in spots):
                        raise ValueError("timestamp mismatch")
                # Centroids in the archive are rounded to .01 pixel.
                for cue in row["task"]:
                    if cue["midi"] in row["ready"] and not any(
                        140<=round(1000*cue["on"])-t<=210
                        and any(s[0]==cue["name"] and abs(s[2]-cue["column"])<=8.005 for s in spots)
                        for t,spots in frames):
                        raise ValueError("no evidence of raw visual permission")


def report(paths):
    pair = [audit(path) for path in paths]
    if len({json.loads(next(p.glob("*/*.json")).read_text())["sources"]["reduced18_capture.py"]
            for p in paths})!=1:
        raise ValueError("different policies")
    verify(pair)
    page = render(pair[0])
    body = page[:page.index("<div>")]
    for delay,batch in zip((20,40),pair):
        rows = sum(batch.values(),[])
        count = sum(map(passed,rows))
        body += f"<h2>{delay} ms delay · {count}/{len(rows)} strict passes</h2>"
        page = render(batch)
        body += page[page.index("<div>"):page.index("</div>")+6]
        for key in ("sector_mm","spool_mm"):
            travel = [r["config"]["geometry"][key] for r in rows]
            peak = max(y-x for x,y,_ in travel)
            label = "Joint cable span" if key=="sector_mm" else "Motor spool span"
            body += f"<p>{label} · maximum {peak:.3f} mm per branch</p>"
        print(delay,count,len(rows))
    return body+page[page.index("</div>")+6:]


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directories",nargs=2,type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    html = report(args.directories)
    with args.output.open("x",encoding="utf8") as f:
        f.write(html)
