"""Diagnostic hypothesis: axial load washer at M1 return housing outlet."""
import xml.etree.ElementTree as ET
import numpy as np

K = 2*200e9*.002*.0012**3/(4*.005**3)
STRAIN = 3*.005/(.002*.0012**2*200e9)


def mount(xml):
    root = ET.fromstring(xml)
    fore = root.find(".//joint[@name='elbow_hinge']/..")
    block = ET.SubElement(fore,"body",name="exit_carrier",pos=".275 .028 -.012")
    ET.SubElement(block,"inertial",pos="0 0 0",mass=".0012",
                  diaginertia="4.24e-8 2e-8 4.24e-8")
    return ET.tostring(root,encoding="unicode")


def install(m):
    j = m.tendon("index_flex_return").id
    k = float(m.tendon_stiffness[j])
    preload = -k*m.tendon_lengthspring[j,1]
    m.tendon_stiffness[j] = 1/(1/k+1/K)
    m.tendon_lengthspring[j,1] = -preload/m.tendon_stiffness[j]
    return dict(original_k=k,series_k=float(m.tendon_stiffness[j]),preload=float(preload))


def measure(rows,seed):
    rng = np.random.default_rng(seed+4230)
    scale = rng.uniform(.97,1.03)
    zero = rng.uniform(-.06,.06)
    play = filtered = 0.
    out = []
    for i,row in enumerate(rows):
        ms = i*.5
        if not 6300<=ms<=7900:
            continue
        # Axially floating ferrule. Assumed small parasitic load from liner
        # motion and housing restraint. Model the analog bridge before ADC.
        force = row[7]+.06*np.tanh(row[15]/10)+.04*(row[3]-row[7])
        strain = STRAIN*force
        play = float(np.clip(play,strain-1.e-6,strain+1.e-6))
        filtered += (1-np.exp(-.5))*(play-filtered)
        if ms>=6400 and i%2==0:
            value = scale*filtered/STRAIN+zero+rng.normal(0,.025)
            out.append([ms,ms+3,round(float(np.clip(value,-1,40))*50)])
    return out
