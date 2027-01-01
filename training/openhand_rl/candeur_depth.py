"""Fixed assembly variants. No runtime position or gravity command."""
import math
import xml.etree.ElementTree as ET
import numpy as np
from .semantic_mass import ARM,neutral

# Forward, vertical (mm), fixed palm inclination below horizontal (rad).
POSES = {"arc":(42,19,.105),"mid":(34,17,.070),"near":(30,14,.08),"deep":(38,16,.10),"high":(42,19,.105)}
POSES["light"] = POSES["level"] = POSES["arc"]
from .candeur_link import BUILDS,fit
POSES.update(dict.fromkeys(BUILDS,POSES["arc"]))
SEGMENTS = {"probe":0,"whiteG":0,"flatE":1,"sharpF":4}


def angles(forward,rise):
    y = .32*(math.cos(-.9)+math.cos(.6))+forward*.001
    z = .32*(math.sin(-.9)+math.sin(.6))+rise*.001
    elbow = 2*math.acos(math.hypot(y,z)/.64)
    return math.atan2(z,y)-elbow/2,elbow


def assemble(xml,pose):
    root = ET.fromstring(xml)
    old = neutral(root)
    forward,rise,dip = POSES[pose]
    pitch,elbow = angles(forward,rise)
    shoulder = root.find(".//joint[@name='yaw']/..")
    fore = root.find(".//joint[@name='elbow_hinge']/..")
    wrist = root.find(".//joint[@name='wrist']/..")
    # Re-index all three sectors at build time. Preserve the vertical yaw axis.
    c,s = math.cos(pitch/2)/math.sqrt(2),-math.sin(pitch/2)/math.sqrt(2)
    shoulder.set("quat",f"{c} {-s} {s} {c}")
    shoulder.find("joint[@name='yaw']").set("axis",f"{math.sin(pitch)} 0 {math.cos(pitch)}")
    fore.set("euler",f"0 {-elbow} 0")
    wrist.set("euler",f"0 {pitch+elbow-.6} 0")
    palm = root.find(".//body[@name='mount']")
    c,s = math.cos((.6+dip)/2)/math.sqrt(2),math.sin((.6+dip)/2)/math.sqrt(2)
    palm.set("quat",f"{c} {-s} {s} {-c}")
    # Fixed spring preload differences from unloaded CAD at the indexed pose.
    if pose in BUILDS:
        fit(root,pose)
    if pose in ("arc","level","light",*BUILDS):
        if pose in ("level","light"):
            root.find(".//joint[@name='dev']").set("axis",f"{math.sin(.6)} 0 {math.cos(.6)}")
        # Fixed lower-rate wrist deviation spring with the same neutral preload.
        joint = root.find(".//joint[@name='dev']")
        bias = float(joint.get("springref"))*float(joint.get("stiffness"))
        rate = .095 if pose=="light" else .155
        joint.set("stiffness",str(rate))
        joint.set("springref",str(bias/rate))
    correction = neutral(root)-old
    for name,delta in zip(ARM,correction):
        joint = root.find(f".//joint[@name='{name}']")
        joint.set("springref",str(float(joint.get("springref"))+delta/float(joint.get("stiffness"))))
    return ET.tostring(root,encoding="unicode"),dict(pitch=pitch,elbow=elbow,shift_mm=[forward,rise],
        dip=dip,preload_delta_Nm=correction.tolist())


def sweep(t):
    # Continuous 500 ms half-cosine transitions between slow arm current targets.
    targets = np.array([[0,0,0],[.21,-.30,0],[-.21,.30,0],[.24,.18,0],
                        [-.24,-.18,0],[0,0,.12],[0,0,-.12],[0,0,0]])
    phase = np.clip((t-.8)/.5,0,7)
    i = min(int(phase),6)
    return targets[i]+(.5-.5*math.cos(math.pi*(phase-i)))*(targets[i+1]-targets[i])
