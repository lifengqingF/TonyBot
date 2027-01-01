"""Verify paired non-interference in the frozen unload cohort."""
import json
from pathlib import Path
import sys


def read(file):
    r = json.loads(file.read_text())["rows"][0]
    cfg = r["config"]
    cfg.pop("posture")
    for k in ("elapsed_s","provider_s"):
        cfg["semantic"].pop(k)
    return r


def verify(base):
    normals = index = thumb = 0
    for folder in ("match","fresh","check","index"):
        for f in sorted((base/("unload-"+folder)).glob("*-curl.json")):
            a = read(f)
            b = read(f.with_name(f.name.replace("-curl.json","-relief.json")))
            g = a["config"]
            trip = g["inner"]["trip_us"]
            if trip is None or folder=="index":
                if a!=b:
                    raise ValueError(f"unexpected control change {f}")
                normals += int(trip is None)
                index += int(trip is not None)
                continue
            thumb += 1
            cutoff = g["interlock"]["apply_us"]
            before = lambda cfg: [x for x in cfg["unload_rows"] if x[0]*1000<cutoff]
            if (a["passed"] or a["sustained"] or "encoder_trip" not in a["faults"]
                    or cutoff-trip!=1875 or before(g)!=before(b["config"])
                    or any(x[13]!=0 for x in g["unload_rows"] if x[0]*1000>=cutoff)
                    or abs(g["thumb_return"]["trace"][-1][-1])>1e-8):
                raise ValueError(f"drive/latch violation {f}")
    if (normals,index,thumb)!=(7,4,28):
        raise ValueError("incomplete paired cohort")
    print("Unchanged normal pairs",normals,"unchanged M1 pairs",index,"verified M11 latches",thumb)


if __name__=="__main__":
    verify(Path(sys.argv[1]))
