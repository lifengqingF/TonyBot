"""Sagittal reflection for a symmetric drill on an ordinary ascending keyboard."""
from dataclasses import replace
import xml.etree.ElementTree as ET
import numpy as np

X = (-1,1,1)
AXIAL = (1,-1,-1)


def reflect_rig(xml):
    """Mirror robot subtrees only. Matched pull/return winding defines positive current."""
    root = ET.fromstring(xml)
    for body in root.findall("./worldbody/body"):
        if body.get("name","").startswith("piano_"):
            continue
        for elem in body.iter():
            if any(k in elem.attrib for k in ("axisangle","xyaxes","zaxis","fullinertia","mesh")):
                raise ValueError("unsupported mirror geometry")
            for attr,sign in (("pos",X),("fromto",X*2),("quat",(1,*AXIAL)),("euler",AXIAL)):
                if attr in elem.attrib:
                    elem.set(attr," ".join(str(float(v)*s) for v,s in zip(elem.get(attr).split(),sign,strict=True)))
            if elem.tag=="joint":
                kind = elem.get("type","hinge")
                if kind not in ("hinge","slide") or "axis" not in elem.attrib:
                    raise ValueError("expected explicit revolute or slider axis")
                sign = AXIAL if kind=="hinge" else X
                elem.set("axis"," ".join(str(float(v)*s) for v,s in zip(elem.get("axis").split(),sign,strict=True)))
    return ET.tostring(root,encoding="unicode")


def canonical_rays(cal):
    # Reflected camera mount AND horizontal image reversal, fused at ray sampling.
    return tuple(replace(c,origin_m=tuple(np.asarray(c.origin_m)*X),
                         axes=tuple(map(tuple,np.asarray(c.axes)*X))) for c in cal)


def drill(task):
    # D4 is a symmetry point for black/white keys. Only an exercise.
    if any(not 60<=cue.midi<=91 for cue in task):
        raise ValueError("outside paired keyboard")
    return tuple(replace(cue,midi=124-cue.midi,column=-cue.column) for cue in task)


def currents(request,polarity):
    signs = np.asarray(polarity)
    if signs.shape!=(18,) or not np.isin(signs,(-1,1)).all():
        raise ValueError("need all 18 winding signs")
    if np.shape(request)!=(18,) or not np.isfinite(request).all():
        raise ValueError("invalid current requests")
    return signs*request
