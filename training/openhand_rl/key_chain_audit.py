"""Read the physical D5 trace separately from note registration and sound."""
import csv
import json
from pathlib import Path
import sys


def report(p):
    row = json.loads(p.read_text())["rows"][0]
    chain = row["config"]["chain"]
    spans = [[a*.5,b*.5] for a,b,d,k in row["contacts"]
             if d=="index_pad" and k=="piano_key_74_surface_0"]
    result = dict(file=p.as_posix(),scheduled_ms=6800,scheduled_off_ms=7700,
                  contact_spans_ms=spans,peak_mm=chain["peak_mm"])
    for name,kind in (("press","key_on"),("release","key_off")):
        edges = [e for e in chain["physical"] if e["edge"]==name]
        result[name+"_interpolated_ms"] = [round(e["interpolated"],4) for e in edges]
        result[name+"_tick_ms"] = [round(e["bracket"][1],3) for e in edges]
        result[kind+"_ms"] = [round(e["time_s"]*1000,3) for e in chain["registered"] if e["type"]==kind]
    result["rearm_ms"] = [round(e["bracket"][1],3) for e in chain["physical"]
                           if e["edge"]=="release" and not e["pressed_after"]]
    result["audio_ms"] = chain["audio_output_ms"]
    return result


if __name__=="__main__":
    rows = [report(p) for name in sys.argv[2:] for p in sorted(Path("artifacts/reduced18",name).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        writer = csv.DictWriter(out,list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
