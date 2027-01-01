"""CAD tube and finger mass ablations. Only XML construction uses CAD dynamics."""
from dataclasses import dataclass
from math import pi
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
from .reduced18_sector_balance import ARM
from .reduced18_drive import MOTORS
from .reduced18_nine_screen import FIXTURES


VARIANTS = dict(polymer=dict(density=1200),composite=dict(density=1600),
                aluminum=dict(density=2700),balanced=dict(density=1200,trim=True),
                fingers=dict(link=.85),preload=dict(preload=.90),rate=dict(rate=1.20),
                tuned=dict(density=1200,rate=1.20,trim=True),
                combined=dict(density=1200,link=.85,preload=.90,rate=1.20,trim=True))


def tube(density):
    # Two 10 g annular end fittings centered 10 mm in from the ends.
    length,outer,inner = .320,.018,.015
    mass = density*pi*(outer**2-inner**2)*length
    r2 = outer**2+inner**2
    axial = .5*mass*r2+.020*.015**2
    transverse = mass*(3*r2+length**2)/12+.020*(.150**2+.5*.015**2)
    return mass+.020,(axial,transverse,transverse)


def neutral(root):
    m = mj.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    return np.array([d.qfrc_bias[m.joint(x).dofadr[0]] for x in ARM])


@dataclass(frozen=True)
class Mass:
    base: str
    density: int = 0
    link: float = 1.
    preload: float = 1.
    rate: float = 1.
    trim: bool = False

    @property
    def yaw(self):
        return FIXTURES[self.base].yaw

    def mount(self,xml):
        root = ET.fromstring(FIXTURES[self.base].mount(xml))

        if self.density:
            mass,inertia = tube(self.density)
            for name in ("yaw","elbow_hinge"):
                body = root.find(f".//joint[@name='{name}']/..")
                ET.SubElement(body,"inertial",pos=".16 0 0",mass=str(mass),
                              diaginertia=" ".join(map(str,inertia)))
        for g in root.iter("geom"):
            if "_bone" in g.get("name",""):
                g.set("mass",str(float(g.get("mass"))*self.link))
        for t in root.find("tendon"):
            if t.get("name","").rsplit("_",1)[0] in MOTORS[:11]:
                k = float(t.get("stiffness"))
                length = float(t.get("springlength").split()[1])
                t.set("stiffness",str(k*self.rate))
                t.set("springlength",f"-1.5 {length*self.preload/self.rate}")
        if self.trim:
            # Install fixed spring preload correction once at neutral.
            for name,delta in zip(ARM,correction(self.density,self.link)):
                j = root.find(f".//joint[@name='{name}']")
                j.set("springref",str(float(j.get("springref"))+delta/float(j.get("stiffness"))))
        return ET.tostring(root,encoding="unicode")


def correction(density,link):
    from .reduced18_margin_model import bench
    delta = []
    def measure(xml):
        original = ET.fromstring(Mass("reference").mount(xml))
        revised = ET.fromstring(Mass("reference",density,link).mount(xml))
        delta.extend(neutral(revised)-neutral(original))
        return ET.tostring(original,encoding="unicode")
    bench(20295400,42,.675,support=measure)
    return delta
