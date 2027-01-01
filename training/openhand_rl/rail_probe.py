"""Offline trace for anonymous rail contacts, run in a separate process."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
from .piano import Piano
from .route_screen import fixture
from .reduced18_margin import trial


def check(base):
    old = Piano.step
    hits = {}

    def instrument(p,*a,**kw):
        result = old(p,*a,**kw)
        m,d = p.model,p.data
        rail = m.geom("front_rail").id
        for c in d.contact:
            if rail not in c.geom:
                continue
            other = int(sum(c.geom)-rail)
            if other in hits:
                continue
            geom = m.geom(other)
            body = int(m.geom_bodyid[other])
            hits[other] = dict(geom=geom.name,size=geom.size.tolist(),
                               joints=[m.joint(i).name for i in range(m.njnt)
                                       if m.jnt_bodyid[i]==body],
                               first_ms=round(d.time*1000-.5,3),
                               xyz_mm=(1000*c.pos).tolist())
        return result

    with patch.object(Piano,"step",instrument):
        row = trial(20311751,"scale",900,42,.675,profile="screen",
                    fixture=fixture("stage2","stackHi"),delay="40",dual=True,lead=True,
                    spacing=True,semantic="direct",braking="cable",routing=True,
                    axis_caps=[.675 if j in (1,3,5,7,11,12,18) else .5 for j in range(1,19)],
                    inner="ssi",interlock=("relief",11,3317),seat="stock",
                    wave="broad",posture="curl",rail=True)
    path = next((base/"unload-rail").glob("*3317*curl.json"))
    reference = json.loads(path.read_text())["rows"][0]
    for name in ("contacts","events","faults","sustained"):
        if row[name]!=reference[name]:
            raise ValueError(name)
    with (base/"rail-probe.json").open("x") as stream:
        json.dump(hits,stream,indent=2)


if __name__=="__main__":
    check(Path(sys.argv[1]))
